import json
import logging
import os
import re
import urllib.request

from flask import Blueprint, jsonify

from app.admin import visible_clients
from app.auth import current_user, login_required, require_roles
from app.db import get_db, rows
from app.projetos import list_projects
from app.validation import json_object, text


bp = Blueprint("cerebro", __name__, url_prefix="/api")
logger = logging.getLogger(__name__)


def entities(user):
    clients = visible_clients(user)
    result = [dict(tipo="cl", id=row["id_cliente"], nome=row["nome"]) for row in clients]
    for kind, sql, key in (
        ("sv", "SELECT id_servico AS id,nome FROM Servico", "id"),
        ("cm", "SELECT id_componente AS id,nome FROM Componente", "id"),
        ("pf", "SELECT id_profissional AS id,nome FROM Profissional", "id"),
    ):
        result.extend(dict(tipo=kind, id=row[key], nome=row["nome"]) for row in rows(sql))
    return result


def linked_entities(content, available):
    linked = []
    for match in re.findall(r"\[\[([^\]]+)\]\]", content or ""):
        linked.extend(item for item in available if item["nome"].lower() == match.strip().lower())
    return linked


def ask_anthropic(prompt):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    body = json.dumps({
        "model": os.environ.get("AUTOTECH_MODELO", "claude-sonnet-5-5"),
        "max_tokens": 700,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            return json.load(response)["content"][0]["text"].strip()
    except (OSError, ValueError, KeyError, IndexError) as error:
        logger.warning("Não foi possível consultar a API da Anthropic: %s", error)
        return None


RULES = [
    (r"c[âa]mera|cftv|seguran", 1), (r"luz|ilumin|l[âa]mpada", 2),
    (r"port[ãa]o|acesso|fechadura", 3), (r"rede|wi-?fi|internet|servidor", 4),
    (r"el[ée]tric|tomada|fia[çc]", 5), (r"computador|notebook|formatar", 6),
    (r"reforma|pintura|reparo", 7), (r"limpeza|faxina", 8),
]
MATERIALS = {1: [1, 5], 2: [3, 2], 3: [4, 2], 4: [5], 5: [2], 6: [5]}


def rule_analysis(content):
    service_id = next((service for pattern, service in RULES if re.search(pattern, content.lower())), 2)
    return {
        "servico": service_id,
        "prioridade": "Alta" if re.search(r"urgente|parou|queimou", content.lower()) else "Média",
        "componentes": MATERIALS.get(service_id, []),
        "mensagem": "Recebemos seu pedido e enviaremos a proposta em breve.",
        "origem": "Regras",
    }


def analyze_request(content):
    services = rows("SELECT id_servico AS id,nome FROM Servico")
    components = rows("SELECT id_componente AS id,nome FROM Componente")
    prompt = (
        'Responda somente com JSON, sem markdown, no formato {"servico":id,"prioridade":"Alta|Média|Baixa",'
        '"componentes":[ids],"mensagem":"resposta curta ao cliente, em português"}. Serviços: %s. '
        "Componentes: %s. Pedido do cliente: %s"
    ) % (json.dumps(services, ensure_ascii=False), json.dumps(components, ensure_ascii=False), content)
    response = ask_anthropic(prompt)
    suggestion = None
    if response:
        try:
            suggestion = json.loads(re.sub(r"```json|```", "", response).strip())
            suggestion["origem"] = "IA"
        except (json.JSONDecodeError, TypeError):
            logger.warning("A resposta da IA não estava no formato JSON esperado.")
    if not suggestion or suggestion.get("servico") not in [service["id"] for service in services]:
        suggestion = rule_analysis(content)
    suggestion["componentes"] = [
        component_id for component_id in suggestion.get("componentes", [])
        if component_id in [component["id"] for component in components]
    ]
    if suggestion.get("prioridade") not in ("Alta", "Média", "Baixa"):
        suggestion["prioridade"] = "Média"
    return suggestion


@bp.get("/notas")
@login_required
def notas():
    require_roles("Admin", "Profissional")
    return jsonify(rows("SELECT * FROM Nota ORDER BY id_nota"))


@bp.post("/notas")
@login_required
def nova_nota():
    user = require_roles("Admin", "Profissional")
    data = json_object()
    title = text(data.get("titulo"), "um título", 1, 80)
    content = text(data.get("texto"), "um texto", 1, 5000)
    get_db().execute(
        "INSERT INTO Nota (titulo,texto,autor) VALUES (?,?,?)",
        (title, content, user["nome"]),
    )
    get_db().commit()
    return jsonify(ok=True), 201


@bp.get("/grafo")
@login_required
def grafo():
    user = require_roles("Admin", "Profissional")
    available, projects = entities(user), list_projects(user)
    notes = rows("SELECT * FROM Nota ORDER BY id_nota")
    edges = []
    for project in projects:
        project_key = "pj%d" % project["id_projeto"]
        edges.extend((
            ["cl%d" % project["id_cliente"], project_key],
            ["sv%d" % project["id_servico"], project_key],
        ))
        edges.extend([[project_key, "cm%d" % item["id_componente"]] for item in project["componentes"]])
    for note in notes:
        edges.extend([
            ["nt%d" % note["id_nota"], item["tipo"] + str(item["id"])]
            for item in linked_entities(note["texto"], available)
        ])

    def column(kind, items, key):
        return [dict(k=kind + str(item[key]), n=item["nome"]) for item in items]

    client_rows = visible_clients(user)
    columns = [
        ["Clientes", column("cl", client_rows, "id_cliente")],
        ["Serviços", column("sv", rows("SELECT * FROM Servico"), "id_servico")],
        ["Projetos", [dict(k="pj%d" % p["id_projeto"], n="#%d %s" % (p["id_projeto"], p["descricao"])) for p in projects]],
        ["Materiais", column("cm", rows("SELECT * FROM Componente"), "id_componente")],
        ["Notas", [dict(k="nt%d" % note["id_nota"], n=note["titulo"]) for note in notes]],
    ]
    return jsonify(colunas=columns, arestas=edges)


@bp.post("/analisar")
@login_required
def analisar():
    data = json_object()
    content = text(data.get("texto"), "uma descrição", 1, 2000)
    return jsonify(analyze_request(content))


@bp.post("/perguntar")
@login_required
def perguntar():
    user = require_roles("Admin", "Profissional")
    data = json_object()
    question = text(data.get("pergunta"), "uma pergunta", 1, 1000)
    available = entities(user)
    question_lower = question.lower()
    hits = {
        item["tipo"] + str(item["id"])
        for item in available if item["nome"].lower() in question_lower
    }
    destination, context = set(hits), []
    for project in list_projects(user):
        keys = {
            "cl%d" % project["id_cliente"],
            "sv%d" % project["id_servico"],
            "pf%d" % project["id_profissional"],
        } | {"cm%d" % component["id_componente"] for component in project["componentes"]}
        if keys & hits or not hits:
            destination |= {"pj%d" % project["id_projeto"]} | (keys - {"pf%d" % project["id_profissional"]})
            materials = ", ".join(
                "%dx %s" % (component["quantidade"], component["nome"])
                for component in project["componentes"]
            )
            history = ", ".join(
                "%s em %s" % (item["status"], item["data_hora"][:10])
                for item in project["historico"]
            )
            context.append(
                "Projeto #%d: %s | status %s | prioridade %s | cliente %s | serviço %s | "
                "profissional %s | materiais %s | histórico %s" % (
                    project["id_projeto"], project["descricao"], project["status"],
                    project["prioridade"], project["cliente"], project["servico"],
                    project["profissional"], materials, history,
                )
            )
    for note in rows("SELECT * FROM Nota ORDER BY id_nota"):
        links = {
            item["tipo"] + str(item["id"])
            for item in linked_entities(note["texto"], available)
        }
        if links & hits or note["titulo"].lower() in question_lower or not hits:
            destination.add("nt%d" % note["id_nota"])
            context.append("Nota (%s): %s" % (note["titulo"], note["texto"]))
    context.append("Estoque: " + ", ".join(
        "%s %d" % (component["nome"], component["estoque"])
        for component in rows("SELECT * FROM Componente")
    ))
    context = context[:14]
    response = ask_anthropic(
        "Você é o assistente do AutoTech. Responda em português, de forma curta, usando só o "
        "contexto abaixo. Se faltar informação, diga isso.\nContexto:\n" + "\n".join(context) +
        "\nPergunta: " + question
    )
    return jsonify(resposta=response, contexto=context, destaque=sorted(destination))
