"""Rota Comum PE — Flask, SQLite local ou PostgreSQL no Render."""

import json
import logging
import os
import re
import sqlite3
import unicodedata
import urllib.error
import urllib.request
from functools import wraps
from pathlib import Path

from flask import Flask, g, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE = Path(__file__).resolve().parent
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_POSTGRES = bool(DATABASE_URL)
DEFAULT_DB = BASE / "rota_comum_pe.db"
LEGACY_DB = BASE / "autotech.db"
DB_PATH = os.environ.get(
    "AUTOTECH_DB",
    str(LEGACY_DB if LEGACY_DB.exists() and not DEFAULT_DB.exists() else DEFAULT_DB),
)
PROFILE_OPTIONS = ("Morador", "Estudante", "Pessoa idosa", "Educador", "Agente comunitário")

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None

DB_INTEGRITY_ERRORS = (sqlite3.IntegrityError,)
if psycopg is not None:
    DB_INTEGRITY_ERRORS += (psycopg.IntegrityError,)

app = Flask(__name__, static_folder=str(BASE / "static"))
app.secret_key = os.environ.get("SECRET_KEY") or os.environ.get("AUTOTECH_SECRET") or "chave-local-rota-comum-pe"
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
)

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)


class Database:
    """Uniformiza placeholders para manter as mesmas consultas nos dois bancos."""

    def __init__(self, connection, postgres=False):
        self.connection = connection
        self.postgres = postgres

    def execute(self, statement, params=()):
        if self.postgres:
            statement = statement.replace("?", "%s")
        return self.connection.execute(statement, params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


def connect_database():
    if USE_POSTGRES:
        if psycopg is None:
            raise RuntimeError("Instale psycopg[binary] para usar DATABASE_URL.")
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        return Database(psycopg.connect(url, row_factory=dict_row), postgres=True)
    connection = sqlite3.connect(DB_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return Database(connection)


def sql_statements(path):
    buffer = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("--"):
            continue
        buffer += line + "\n"
        if ";" in line:
            parts = buffer.split(";")
            for statement in parts[:-1]:
                if statement.strip():
                    yield statement.strip()
            buffer = parts[-1]
    if buffer.strip():
        yield buffer.strip()


def migrate_legacy_users(connection):
    if USE_POSTGRES:
        return
    table = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='Usuario'"
    ).fetchone()
    if not table:
        return
    migration = BASE / "migrations" / "001_migrar_usuarios_autotech.sql"
    connection.connection.executescript(migration.read_text(encoding="utf-8"))


def init_database():
    connection = connect_database()
    try:
        schema = BASE / ("schema_postgres.sql" if USE_POSTGRES else "schema.sql")
        if USE_POSTGRES:
            for statement in sql_statements(schema):
                connection.execute(statement)
        else:
            connection.connection.executescript(schema.read_text(encoding="utf-8"))
        migrate_legacy_users(connection)
        seed = BASE / "seed.sql"
        if USE_POSTGRES:
            for statement in sql_statements(seed):
                connection.execute(statement)
        else:
            connection.connection.executescript(seed.read_text(encoding="utf-8"))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def db():
    if "db" not in g:
        g.db = connect_database()
    return g.db


@app.teardown_appcontext
def close_db(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def rows(statement, params=()):
    return [dict(row) for row in db().execute(statement, params).fetchall()]


def error(message, status=400):
    return jsonify(erro=message), status


def request_data():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def authenticated(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "uid" not in session:
            return error("Entre ou crie uma conta para continuar.", 401)
        return view(*args, **kwargs)
    return wrapped


def normalize(text):
    decomposed = unicodedata.normalize("NFKD", str(text or "").casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def ia(prompt):
    """Consulta Anthropic quando configurada; regras locais seguem disponíveis sem a chave."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    payload = json.dumps({
        "model": os.environ.get("AUTOTECH_MODELO", "claude-sonnet-4-5"),
        "max_tokens": 700,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            result = json.load(response)
        return result["content"][0]["text"].strip()
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        logger.warning("Falha na integração Anthropic; usando recomendações locais: %s", exc)
        return None


CATEGORY_TERMS = {
    "Educação": ("estudo", "reforco", "escola", "enem", "vestibular", "leitura", "matematica", "aula"),
    "Cultura e saberes": ("cultura", "maracatu", "musica", "artesanato", "memoria", "saberes", "percussao"),
    "Inclusão digital e maker": ("computador", "internet", "celular", "digital", "programacao", "maker", "robotica", "tecnologia"),
    "Acolhimento e cidadania": ("acolhimento", "documento", "direito", "assistencia", "escuta", "orientacao"),
    "Apoio comunitário": ("alimento", "cesta", "comunidade", "mutirao", "voluntario", "convivencia", "apoio"),
}


def match_recommendations(text, neighborhood, services):
    normalized_text = normalize(text)
    query_tokens = {word for word in re.findall(r"[a-z0-9]+", normalized_text) if len(word) > 2}
    preferred_neighborhood = normalize(neighborhood)
    ranked = []
    for service in services:
        category = service["categoria"]
        category_terms = {normalize(term) for term in CATEGORY_TERMS.get(category, ())}
        category_match = bool(query_tokens & category_terms)
        searchable = normalize(" ".join((
            service["nome"], category, service["descricao"], service["dias_horarios"]
        )))
        service_tokens = set(re.findall(r"[a-z0-9]+", searchable))
        overlap = query_tokens & service_tokens
        service_neighborhood = normalize(service["bairro"])
        neighborhood_match = bool(
            (preferred_neighborhood and preferred_neighborhood in service_neighborhood)
            or (service_neighborhood and service_neighborhood in normalized_text)
        )
        time_match = bool(
            any(term in normalized_text for term in ("manha", "cedo")) and "manha" in normalize(service["dias_horarios"])
            or any(term in normalized_text for term in ("tarde", "apos o almoco")) and "tarde" in normalize(service["dias_horarios"])
            or any(term in normalized_text for term in ("noite", "noturno")) and "noite" in normalize(service["dias_horarios"])
        )
        score = min(len(overlap), 5) + (5 if category_match else 0) + (6 if neighborhood_match else 0) + (2 if time_match else 0)
        reasons = []
        if category_match:
            reasons.append("combina com o tema de " + category.lower())
        elif overlap:
            reasons.append("relaciona-se às palavras do seu pedido")
        if neighborhood_match:
            reasons.append("fica no bairro de " + service["bairro"])
        else:
            reasons.append("fica em " + service["bairro"])
        if time_match:
            reasons.append("tem horário compatível com sua preferência")
        vacancy_text = "vaga disponível" if service["vagas_disponiveis"] == 1 else "vagas disponíveis"
        reasons.append("%d %s" % (service["vagas_disponiveis"], vacancy_text))
        service["motivo"] = "; ".join(reasons) + "."
        service["_score"] = score
        ranked.append(service)
    ranked.sort(key=lambda service: (
        -service["_score"],
        0 if preferred_neighborhood and normalize(service["bairro"]) == preferred_neighborhood else 1,
        -service["vagas_disponiveis"],
        normalize(service["nome"]),
    ))
    return ranked


def ai_rank(text, neighborhood, recommendations):
    if not recommendations or not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    candidates = [{
        "id": item["id_servico"],
        "nome": item["nome"],
        "categoria": item["categoria"],
        "bairro": item["bairro"],
        "horarios": item["dias_horarios"],
        "vagas_disponiveis": item["vagas_disponiveis"],
    } for item in recommendations]
    prompt = (
        "Recomende, em português, ações sociais apenas da lista. Responda somente JSON no formato "
        '{"ordem":[{"id":1,"motivo":"explicação curta baseada no pedido e nos dados"}]}. '
        "Não invente serviços nem vagas. Pedido: %s. Bairro preferido: %s. Serviços: %s"
    ) % (text, neighborhood or "não informado", json.dumps(candidates, ensure_ascii=False))
    result = ia(prompt)
    if not result:
        return None
    try:
        parsed = json.loads(re.sub(r"```(?:json)?|```", "", result).strip())
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict) or not isinstance(parsed.get("ordem"), list):
        return None
    valid = {item["id_servico"]: item for item in recommendations}
    ordered = []
    seen = set()
    for suggestion in parsed.get("ordem", []):
        if not isinstance(suggestion, dict):
            continue
        service_id = suggestion.get("id")
        if type(service_id) is not int or service_id not in valid or service_id in seen:
            continue
        item = valid[service_id]
        reason = suggestion.get("motivo")
        if isinstance(reason, str) and reason.strip():
            item["motivo"] = reason.strip()[:240]
        ordered.append(item)
        seen.add(service_id)
    if not ordered:
        return None
    return ordered + [item for item in recommendations if item["id_servico"] not in seen]


def services_query():
    return rows(
        """SELECT s.id_servico, s.nome, s.categoria, s.descricao, s.dias_horarios,
                  s.vagas_total, s.vagas_disponiveis, c.id_centro, c.nome AS centro,
                  c.bairro, c.endereco, c.telefone, c.acessibilidade
           FROM servicos_acoes s
           JOIN centros_apoio c ON c.id_centro = s.id_centro
           WHERE s.ativo = 1 AND c.ativo = 1
           ORDER BY s.categoria, c.bairro, s.nome"""
    )


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/health")
def health():
    db().execute("SELECT 1")
    return jsonify(status="ok")


@app.post("/api/cadastro")
def cadastro():
    data = request_data()
    if data is None:
        return error("Envie os dados de cadastro em JSON.")
    name = str(data.get("nome") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = data.get("senha") or ""
    profile = data.get("perfil") or "Morador"
    neighborhood = str(data.get("bairro") or "").strip()
    if len(name) < 2 or len(name) > 100:
        return error("Informe um nome com 2 a 100 caracteres.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return error("Informe um e-mail válido.")
    if not isinstance(password, str) or len(password) < 8:
        return error("A senha deve ter pelo menos 8 caracteres.")
    if profile not in PROFILE_OPTIONS:
        return error("Selecione um perfil válido.")
    if len(neighborhood) > 100:
        return error("O bairro deve ter até 100 caracteres.")
    connection = db()
    if connection.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone():
        return error("Este e-mail já está cadastrado.", 409)
    try:
        cursor = connection.execute(
            """INSERT INTO usuarios (nome, email, senha_hash, perfil, bairro)
               VALUES (?, ?, ?, ?, ?) RETURNING id_usuario""",
            (name, email, generate_password_hash(password), profile, neighborhood or None),
        )
        user = cursor.fetchone()
        connection.commit()
    except DB_INTEGRITY_ERRORS:
        connection.rollback()
        return error("Este e-mail já está cadastrado.", 409)
    session.clear()
    session["uid"] = user["id_usuario"]
    return jsonify(ok=True), 201


@app.post("/api/login")
def login():
    data = request_data()
    if data is None:
        return error("Envie e-mail e senha em JSON.")
    email = str(data.get("email") or "").strip().lower()
    password = data.get("senha") or ""
    user = db().execute(
        "SELECT id_usuario, senha_hash FROM usuarios WHERE email = ?", (email,)
    ).fetchone()
    if not user or not isinstance(password, str) or not check_password_hash(user["senha_hash"], password):
        return error("E-mail ou senha incorretos.", 401)
    session.clear()
    session["uid"] = user["id_usuario"]
    return jsonify(ok=True)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/eu")
def current_user():
    if "uid" not in session:
        return jsonify(logado=False)
    user = db().execute(
        "SELECT id_usuario, nome, email, perfil, bairro FROM usuarios WHERE id_usuario = ?",
        (session["uid"],),
    ).fetchone()
    if not user:
        session.clear()
        return jsonify(logado=False)
    return jsonify(logado=True, **dict(user))


@app.get("/api/centros")
def centros():
    return jsonify(rows(
        """SELECT c.id_centro, c.nome, c.descricao, c.endereco, c.bairro, c.cidade,
                  c.telefone, c.acessibilidade,
                  COUNT(s.id_servico) AS total_acoes,
                  COALESCE(SUM(s.vagas_disponiveis), 0) AS vagas_disponiveis
           FROM centros_apoio c
           LEFT JOIN servicos_acoes s ON s.id_centro = c.id_centro AND s.ativo = 1
           WHERE c.ativo = 1
           GROUP BY c.id_centro
           ORDER BY c.bairro, c.nome"""
    ))


@app.get("/api/servicos")
def servicos():
    neighborhood = normalize(request.args.get("bairro", "").strip())
    category = normalize(request.args.get("categoria", "").strip())
    services = [item for item in services_query() if item["vagas_disponiveis"] > 0]
    if neighborhood:
        services = [item for item in services if neighborhood in normalize(item["bairro"])]
    if category:
        services = [item for item in services if category == normalize(item["categoria"])]
    return jsonify(services)


@app.post("/api/recomendar")
def recomendar():
    data = request_data()
    if data is None:
        return error("Envie o pedido em JSON.")
    text = str(data.get("texto") or "").strip()
    neighborhood = str(data.get("bairro") or "").strip()
    if len(text) < 3 or len(text) > 500:
        return error("Descreva sua necessidade com 3 a 500 caracteres.")
    if len(neighborhood) > 100:
        return error("O bairro deve ter até 100 caracteres.")
    if not neighborhood and "uid" in session:
        user = db().execute("SELECT bairro FROM usuarios WHERE id_usuario = ?", (session["uid"],)).fetchone()
        if user:
            neighborhood = user["bairro"] or ""
    recommendations = match_recommendations(text, neighborhood, [
        item for item in services_query() if item["vagas_disponiveis"] > 0
    ])
    source = "Regras locais"
    ai_recommendations = ai_rank(text, neighborhood, recommendations)
    if ai_recommendations is not None:
        recommendations = ai_recommendations
        source = "IA + regras de disponibilidade"
    for item in recommendations:
        item.pop("_score", None)
    message = (
        "Encontramos ações com vagas disponíveis."
        if recommendations else
        "No momento não há ações com vagas disponíveis. Tente outro bairro ou volte mais tarde."
    )
    return jsonify(recomendacoes=recommendations[:6], origem=source, mensagem=message)


@app.get("/api/atendimentos")
@authenticated
def atendimentos():
    return jsonify(rows(
        """SELECT a.id_atendimento, a.status, a.data_solicitacao, a.data_atualizacao,
                  s.id_servico, s.nome AS servico, s.categoria, s.dias_horarios,
                  c.nome AS centro, c.bairro, c.endereco, c.telefone
           FROM atendimentos a
           JOIN servicos_acoes s ON s.id_servico = a.id_servico
           JOIN centros_apoio c ON c.id_centro = s.id_centro
           WHERE a.id_usuario = ?
           ORDER BY a.data_solicitacao DESC, a.id_atendimento DESC""",
        (session["uid"],),
    ))


@app.post("/api/atendimentos")
@authenticated
def criar_atendimento():
    data = request_data()
    if data is None:
        return error("Envie os dados do atendimento em JSON.")
    raw_service_id = data.get("id_servico")
    if isinstance(raw_service_id, bool) or (
        isinstance(raw_service_id, float) and not raw_service_id.is_integer()
    ):
        return error("Selecione um serviço válido.")
    try:
        service_id = int(raw_service_id)
    except (TypeError, ValueError):
        return error("Selecione um serviço válido.")
    if service_id < 1:
        return error("Selecione um serviço válido.")
    connection = db()
    try:
        if not USE_POSTGRES:
            connection.execute("BEGIN IMMEDIATE")
        service = connection.execute(
            """SELECT vagas_disponiveis FROM servicos_acoes
               WHERE id_servico = ? AND ativo = 1""",
            (service_id,),
        ).fetchone()
        if not service:
            connection.rollback()
            return error("Ação não encontrada ou indisponível.", 404)
        if service["vagas_disponiveis"] <= 0:
            connection.rollback()
            return error("Esta ação está sem vagas disponíveis.", 409)
        duplicate = connection.execute(
            """SELECT 1 FROM atendimentos
               WHERE id_usuario = ? AND id_servico = ?
                 AND status IN ('Solicitado', 'Confirmado')""",
            (session["uid"], service_id),
        ).fetchone()
        if duplicate:
            connection.rollback()
            return error("Você já tem uma participação ativa nesta ação.", 409)
        updated = connection.execute(
            """UPDATE servicos_acoes
               SET vagas_disponiveis = vagas_disponiveis - 1
               WHERE id_servico = ? AND ativo = 1 AND vagas_disponiveis > 0
               RETURNING id_servico""",
            (service_id,),
        ).fetchone()
        if not updated:
            connection.rollback()
            return error("As vagas desta ação acabaram. Atualize a busca.", 409)
        cursor = connection.execute(
            """INSERT INTO atendimentos (id_usuario, id_servico, status)
               VALUES (?, ?, 'Confirmado') RETURNING id_atendimento""",
            (session["uid"], service_id),
        )
        booking = cursor.fetchone()
        connection.commit()
    except DB_INTEGRITY_ERRORS:
        connection.rollback()
        return error("Não foi possível reservar. Verifique as vagas e sua participação ativa.", 409)
    return jsonify(id_atendimento=booking["id_atendimento"], status="Confirmado"), 201


@app.post("/api/atendimentos/<int:booking_id>/cancelar")
@authenticated
def cancelar_atendimento(booking_id):
    connection = db()
    try:
        if not USE_POSTGRES:
            connection.execute("BEGIN IMMEDIATE")
        booking = connection.execute(
            """UPDATE atendimentos
               SET status = 'Cancelado', data_atualizacao = CURRENT_TIMESTAMP
               WHERE id_atendimento = ? AND id_usuario = ?
                 AND status IN ('Solicitado', 'Confirmado')
               RETURNING id_servico""",
            (booking_id, session["uid"]),
        ).fetchone()
        if not booking:
            connection.rollback()
            return error("Atendimento ativo não encontrado.", 404)
        connection.execute(
            """UPDATE servicos_acoes
               SET vagas_disponiveis = CASE
                   WHEN vagas_disponiveis < vagas_total THEN vagas_disponiveis + 1
                   ELSE vagas_total END
               WHERE id_servico = ?""",
            (booking["id_servico"],),
        )
        connection.commit()
    except DB_INTEGRITY_ERRORS:
        connection.rollback()
        return error("Não foi possível cancelar este atendimento.", 409)
    return jsonify(status="Cancelado")


init_database()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
