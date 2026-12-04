from datetime import date

from flask import Blueprint, jsonify

from app.auth import current_user, login_required
from app.db import get_db, rows
from app.validation import APIError, json_object, positive_integer, text


bp = Blueprint("projetos", __name__, url_prefix="/api")
STATUS = ("Aberta", "Em andamento", "Concluída")


def list_projects(user):
    clauses, args = [], []
    if user["perfil"] == "Cliente":
        if not user["id_cliente"]:
            return []
        clauses.append("p.id_cliente=?")
        args.append(user["id_cliente"])
    elif user["perfil"] == "Profissional":
        if not user["id_profissional"]:
            return []
        clauses.append("p.id_profissional=?")
        args.append(user["id_profissional"])
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    projects = rows(
        """SELECT p.*, c.nome AS cliente, s.nome AS servico, f.nome AS profissional
           FROM Projeto p JOIN Cliente c ON p.id_cliente=c.id_cliente
           JOIN Servico s ON p.id_servico=s.id_servico
           JOIN Profissional f ON p.id_profissional=f.id_profissional""" + where + " ORDER BY p.id_projeto",
        args,
    )
    for project in projects:
        project["componentes"] = rows(
            """SELECT k.id_componente, k.nome, k.preco, pc.quantidade FROM ProjetoComponente pc
               JOIN Componente k ON pc.id_componente=k.id_componente WHERE pc.id_projeto=?""",
            (project["id_projeto"],),
        )
        project["custo_estimado"] = sum(
            component["quantidade"] * component["preco"] for component in project["componentes"]
        )
        project["historico"] = rows(
            "SELECT status,data_hora,autor FROM StatusHistorico WHERE id_projeto=? ORDER BY id_historico",
            (project["id_projeto"],),
        )
    return projects


def create_project(data, user):
    description = text(data.get("descricao"), "uma descrição", 1, 2000)
    if user["perfil"] not in ("Admin", "Cliente"):
        raise APIError("Somente Admin ou Cliente pode criar projetos.", 403)
    client_id = positive_integer(data.get("id_cliente"), "cliente")
    if user["perfil"] == "Cliente" and user["id_cliente"] != client_id:
        raise APIError("Clientes só podem abrir projetos para o próprio cadastro.", 403)
    service_id = positive_integer(data.get("id_servico"), "serviço")
    professional_id = positive_integer(data.get("id_profissional"), "profissional")
    priority = data.get("prioridade", "Média")
    if priority not in ("Alta", "Média", "Baixa"):
        raise APIError("Prioridade inválida.")
    deadline = data.get("prazo")
    if deadline is not None:
        if not isinstance(deadline, str):
            raise APIError("Informe um prazo no formato AAAA-MM-DD.")
        try:
            date.fromisoformat(deadline)
        except ValueError as exc:
            raise APIError("Informe um prazo no formato AAAA-MM-DD.") from exc
    component_ids = data.get("componentes", [])
    if not isinstance(component_ids, list) or len(component_ids) > 100:
        raise APIError("A lista de componentes é inválida.")
    component_ids = list(dict.fromkeys(positive_integer(value, "componente") for value in component_ids))
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            """INSERT INTO Projeto
               (descricao,prioridade,id_cliente,id_servico,id_profissional,prazo,data_atualizacao)
               VALUES (?,?,?,?,?,?,CURRENT_TIMESTAMP)""",
            (description, priority, client_id, service_id, professional_id, deadline),
        )
        project_id = cursor.lastrowid
        for component_id in component_ids:
            updated = connection.execute(
                "UPDATE Componente SET estoque=estoque-1 WHERE id_componente=? AND estoque>=1",
                (component_id,),
            )
            if updated.rowcount != 1:
                exists = connection.execute(
                    "SELECT 1 FROM Componente WHERE id_componente=?", (component_id,)
                ).fetchone()
                if exists:
                    raise APIError("Estoque insuficiente para um dos componentes.", 409)
                raise APIError("Componente não encontrado.", 404)
            connection.execute(
                "INSERT INTO ProjetoComponente (id_projeto,id_componente,quantidade) VALUES (?,?,1)",
                (project_id, component_id),
            )
        connection.execute(
            "INSERT INTO StatusHistorico (id_projeto,status,autor) VALUES (?,?,?)",
            (project_id, "Aberta", user["nome"]),
        )
        connection.commit()
        return project_id
    except Exception:
        connection.rollback()
        raise


def advance_project(project_id, user):
    if user["perfil"] == "Cliente":
        raise APIError("Clientes não podem avançar o status dos projetos.", 403)
    if user["perfil"] not in ("Admin", "Profissional"):
        raise APIError("Você não tem permissão para esta ação.", 403)
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        project = connection.execute(
            "SELECT status,id_profissional FROM Projeto WHERE id_projeto=?", (project_id,)
        ).fetchone()
        if project is None:
            raise APIError("Projeto não encontrado.", 404)
        if user["perfil"] == "Profissional" and project["id_profissional"] != user["id_profissional"]:
            raise APIError("Profissionais só podem avançar projetos atribuídos a eles.", 403)
        index = STATUS.index(project["status"])
        if index == len(STATUS) - 1:
            raise APIError("O projeto já está concluído.", 409)
        new_status = STATUS[index + 1]
        connection.execute(
            "UPDATE Projeto SET status=?,data_atualizacao=CURRENT_TIMESTAMP WHERE id_projeto=?",
            (new_status, project_id),
        )
        connection.execute(
            "INSERT INTO StatusHistorico (id_projeto,status,autor) VALUES (?,?,?)",
            (project_id, new_status, user["nome"]),
        )
        connection.commit()
        return new_status
    except Exception:
        connection.rollback()
        raise


@bp.get("/projetos")
@login_required
def projetos():
    return jsonify(list_projects(current_user()))


@bp.post("/projetos")
@login_required
def criar():
    project_id = create_project(json_object(), current_user())
    return jsonify(id_projeto=project_id), 201


@bp.post("/projetos/<int:project_id>/avancar")
@login_required
def avancar(project_id):
    return jsonify(status=advance_project(project_id, current_user()))
