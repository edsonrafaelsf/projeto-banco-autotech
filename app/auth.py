import threading
import time
from collections import defaultdict
from functools import wraps

from flask import Blueprint, jsonify, session, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db
from app.validation import APIError, email_address, json_object, password, text


bp = Blueprint("auth", __name__, url_prefix="/api")
_login_attempts = defaultdict(list)
_attempts_lock = threading.Lock()
_attempt_window = 10 * 60
_max_attempts = 5


def current_user():
    uid = session.get("uid")
    if uid is None:
        return None
    return get_db().execute("SELECT * FROM Usuario WHERE id_usuario=?", (uid,)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            raise APIError("Faça login.", 401)
        return view(*args, **kwargs)
    return wrapped


def require_roles(*roles):
    user = current_user()
    if user is None:
        raise APIError("Faça login.", 401)
    if user["perfil"] not in roles:
        raise APIError("Você não tem permissão para esta ação.", 403)
    return user


def _attempt_key(email):
    return request.remote_addr or "unknown", email


def _prune_attempts(key, now):
    _login_attempts[key] = [stamp for stamp in _login_attempts[key] if now - stamp < _attempt_window]


@bp.post("/cadastro")
def cadastro():
    data = json_object()
    nome = text(data.get("nome"), "um nome válido", 2, 60)
    email = email_address(data.get("email"))
    senha = password(data.get("senha"))
    perfil = data.get("perfil", "Cliente")
    if perfil not in ("Cliente", "Profissional"):
        raise APIError("O perfil deve ser Cliente ou Profissional.")
    connection = get_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute("SELECT 1 FROM Usuario WHERE email=?", (email,)).fetchone():
            raise APIError("Este e-mail já está cadastrado.", 409)
        if connection.execute("SELECT COUNT(*) FROM Usuario").fetchone()[0] == 0:
            perfil = "Admin"
        cursor = connection.execute(
            "INSERT INTO Usuario (nome,email,senha_hash,perfil) VALUES (?,?,?,?)",
            (nome, email, generate_password_hash(senha), perfil),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    session.clear()
    session["uid"] = cursor.lastrowid
    return jsonify(ok=True), 201


@bp.post("/login")
def login():
    data = json_object()
    email = email_address(data.get("email"))
    senha = data.get("senha")
    key = _attempt_key(email)
    now = time.monotonic()
    with _attempts_lock:
        _prune_attempts(key, now)
        if len(_login_attempts[key]) >= _max_attempts:
            raise APIError("Muitas tentativas de login. Tente novamente em 10 minutos.", 429)
    user = get_db().execute("SELECT * FROM Usuario WHERE email=?", (email,)).fetchone()
    if not user or not isinstance(senha, str) or not check_password_hash(user["senha_hash"], senha):
        with _attempts_lock:
            _prune_attempts(key, time.monotonic())
            _login_attempts[key].append(time.monotonic())
        raise APIError("E-mail ou senha incorretos.", 401)
    with _attempts_lock:
        _login_attempts.pop(key, None)
    session.clear()
    session["uid"] = user["id_usuario"]
    return jsonify(ok=True)


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.get("/eu")
def eu():
    user = current_user()
    if user is None:
        session.clear()
        return jsonify(logado=False)
    return jsonify(
        logado=True,
        id_usuario=user["id_usuario"],
        nome=user["nome"],
        email=user["email"],
        perfil=user["perfil"],
        id_cliente=user["id_cliente"],
        id_profissional=user["id_profissional"],
    )
