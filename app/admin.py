from flask import Blueprint, jsonify

from app.auth import current_user, login_required, require_roles
from app.db import get_db, rows
from app.validation import APIError, json_object, optional_phone, positive_integer, text


bp = Blueprint("admin", __name__, url_prefix="/api")


def visible_clients(user):
    if user["perfil"] == "Admin":
        return rows("SELECT * FROM Cliente ORDER BY nome")
    if user["perfil"] == "Cliente":
        if not user["id_cliente"]:
            return []
        return rows("SELECT * FROM Cliente WHERE id_cliente=?", (user["id_cliente"],))
    if not user["id_profissional"]:
        return []
    return rows(
        """SELECT DISTINCT c.* FROM Cliente c JOIN Projeto p ON p.id_cliente=c.id_cliente
           WHERE p.id_profissional=? ORDER BY c.nome""",
        (user["id_profissional"],),
    )


@bp.get("/dados")
@login_required
def dados():
    user = current_user()
    return jsonify(
        clientes=visible_clients(user),
        profissionais=rows("SELECT * FROM Profissional ORDER BY nome"),
        servicos=rows("SELECT * FROM Servico ORDER BY nome"),
        componentes=rows("SELECT * FROM Componente ORDER BY nome"),
    )


@bp.post("/clientes")
@login_required
def criar_cliente():
    require_roles("Admin")
    data = json_object()
    name = text(data.get("nome"), "um nome válido", 2, 100)
    phone = optional_phone(data.get("telefone"))
    cursor = get_db().execute("INSERT INTO Cliente (nome,telefone) VALUES (?,?)", (name, phone))
    get_db().commit()
    return jsonify(id_cliente=cursor.lastrowid, nome=name, telefone=phone), 201


@bp.get("/usuarios")
@login_required
def usuarios():
    require_roles("Admin")
    return jsonify(rows(
        """SELECT id_usuario,nome,email,perfil,data_cadastro,id_cliente,id_profissional
           FROM Usuario ORDER BY id_usuario"""
    ))


@bp.patch("/usuarios/<int:user_id>")
@login_required
def vincular_usuario(user_id):
    require_roles("Admin")
    data = json_object()
    if set(data) == {"id_cliente"}:
        field, table, column = "id_cliente", "Cliente", "id_cliente"
        expected_profile = "Cliente"
    elif set(data) == {"id_profissional"}:
        field, table, column = "id_profissional", "Profissional", "id_profissional"
        expected_profile = "Profissional"
    else:
        raise APIError("Informe somente id_cliente ou id_profissional.")
    target = data[field]
    user = get_db().execute("SELECT perfil FROM Usuario WHERE id_usuario=?", (user_id,)).fetchone()
    if user is None:
        raise APIError("Usuário não encontrado.", 404)
    if user["perfil"] != expected_profile:
        raise APIError("O vínculo informado não corresponde ao perfil do usuário.", 422)
    if target is not None:
        target = positive_integer(target, field)
        if not get_db().execute("SELECT 1 FROM %s WHERE %s=?" % (table, column), (target,)).fetchone():
            raise APIError("Cadastro relacionado não encontrado.", 404)
    other_field = "id_profissional" if field == "id_cliente" else "id_cliente"
    get_db().execute(
        "UPDATE Usuario SET %s=?,%s=NULL WHERE id_usuario=?" % (field, other_field),
        (target, user_id),
    )
    get_db().commit()
    return jsonify(ok=True, **{field: target, other_field: None})
@bp.post("/componentes/<int:component_id>/repor")
@login_required
def repor_componente(component_id):
    require_roles("Admin", "Profissional")
    data = json_object()
    quantity = positive_integer(data.get("quantidade"), "quantidade")
    cursor = get_db().execute(
        "UPDATE Componente SET estoque=estoque+? WHERE id_componente=?",
        (quantity, component_id),
    )
    if cursor.rowcount == 0:
        get_db().rollback()
        raise APIError("Componente não encontrado.", 404)
    get_db().commit()
    stock = get_db().execute(
        "SELECT estoque FROM Componente WHERE id_componente=?", (component_id,)
    ).fetchone()["estoque"]
    return jsonify(ok=True, estoque=stock)


@bp.get("/admin/backup")
@login_required
def backup():
    require_roles("Admin")
    backup_data = {}
    tables = get_db().execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    for (name,) in tables:
        columns = [
            row["name"] for row in get_db().execute('PRAGMA table_info("%s")' % name)
            if row["name"] != "senha_hash"
        ]
        if columns:
            selected = ",".join('"%s"' % column for column in columns)
            backup_data[name] = rows('SELECT %s FROM "%s"' % (selected, name))
    return jsonify(backup_data)
