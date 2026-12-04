import sqlite3
from pathlib import Path

import pytest

from app import create_app
from app.db import get_db


@pytest.fixture
def application(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTECH_DB", str(tmp_path / "autotech-test.db"))
    app = create_app()
    app.config.update(TESTING=True)
    return app


def request_with_csrf(client, method, path, payload=None):
    token = client.get("/api/csrf").get_json()["csrf_token"]
    return client.open(
        path,
        method=method,
        json=payload,
        headers={"X-CSRF-Token": token},
    )


def register(client, name="Admin Teste", email="admin@example.test", password="senha123", profile="Cliente"):
    return request_with_csrf(client, "POST", "/api/cadastro", {
        "nome": name,
        "email": email,
        "senha": password,
        "perfil": profile,
    })


def test_signup_duplicate_password_and_login(application):
    admin = application.test_client()
    response = register(admin)
    assert response.status_code == 201
    assert admin.get("/api/eu").get_json()["perfil"] == "Admin"

    duplicate = register(admin)
    assert duplicate.status_code == 409
    short_password = register(
        application.test_client(), email="short@example.test", password="short"
    )
    assert short_password.status_code == 400

    login_client = application.test_client()
    wrong = request_with_csrf(login_client, "POST", "/api/login", {
        "email": "admin@example.test",
        "senha": "incorreta",
    })
    assert wrong.status_code == 401
    success = request_with_csrf(login_client, "POST", "/api/login", {
        "email": "admin@example.test",
        "senha": "senha123",
    })
    assert success.status_code == 200
    assert login_client.get("/api/eu").get_json()["logado"] is True


def test_login_rate_limit(application):
    register(application.test_client())
    client = application.test_client()
    for _ in range(5):
        response = request_with_csrf(client, "POST", "/api/login", {
            "email": "admin@example.test",
            "senha": "incorreta",
        })
        assert response.status_code == 401
    limited = request_with_csrf(client, "POST", "/api/login", {
        "email": "admin@example.test",
        "senha": "incorreta",
    })
    assert limited.status_code == 429
    assert "erro" in limited.get_json()


def test_project_stock_transaction_cost_and_history(application):
    client = application.test_client()
    register(client)
    with application.app_context():
        db = get_db()
        db.execute("UPDATE Componente SET estoque=0,preco=17.5 WHERE id_componente=1")
        db.commit()
        project_count = db.execute("SELECT COUNT(*) FROM Projeto").fetchone()[0]

    insufficient = request_with_csrf(client, "POST", "/api/projetos", {
        "descricao": "Projeto sem estoque",
        "id_cliente": 1,
        "id_servico": 1,
        "id_profissional": 1,
        "componentes": [1],
    })
    assert insufficient.status_code == 409
    with application.app_context():
        db = get_db()
        assert db.execute("SELECT COUNT(*) FROM Projeto").fetchone()[0] == project_count
        assert db.execute("SELECT estoque FROM Componente WHERE id_componente=1").fetchone()[0] == 0
        db.execute("UPDATE Componente SET estoque=1 WHERE id_componente=1")
        db.commit()

    created = request_with_csrf(client, "POST", "/api/projetos", {
        "descricao": "Projeto com material",
        "id_cliente": 1,
        "id_servico": 1,
        "id_profissional": 1,
        "componentes": [1],
    })
    assert created.status_code == 201
    project_id = created.get_json()["id_projeto"]
    project = next(
        item for item in client.get("/api/projetos").get_json()
        if item["id_projeto"] == project_id
    )
    assert project["custo_estimado"] == 17.5
    assert project["historico"][0]["status"] == "Aberta"
    with application.app_context():
        assert get_db().execute(
            "SELECT estoque FROM Componente WHERE id_componente=1"
        ).fetchone()[0] == 0


def test_roles_and_project_status_history(application):
    admin = application.test_client()
    register(admin)
    customer = application.test_client()
    register(customer, "Conta Cliente", "customer@example.test", profile="Cliente")
    professional = application.test_client()
    register(professional, "Conta Profissional", "pro@example.test", profile="Profissional")

    linked_client = request_with_csrf(admin, "PATCH", "/api/usuarios/2", {"id_cliente": 1})
    linked_professional = request_with_csrf(
        admin, "PATCH", "/api/usuarios/3", {"id_profissional": 2}
    )
    assert linked_client.status_code == 200
    assert linked_professional.status_code == 200

    customer_projects = customer.get("/api/projetos").get_json()
    assert customer_projects
    assert all(project["id_cliente"] == 1 for project in customer_projects)
    assert request_with_csrf(customer, "POST", "/api/projetos/2/avancar", {}).status_code == 403

    assigned = professional.get("/api/projetos").get_json()
    assert assigned
    assert all(project["id_profissional"] == 2 for project in assigned)
    assert request_with_csrf(
        professional, "POST", "/api/componentes/1/repor", {"quantidade": 1}
    ).status_code == 200
    assert request_with_csrf(professional, "POST", "/api/projetos/1/avancar", {}).status_code == 403
    advance = request_with_csrf(professional, "POST", "/api/projetos/2/avancar", {})
    assert advance.status_code == 200
    with application.app_context():
        history = get_db().execute(
            "SELECT status FROM StatusHistorico WHERE id_projeto=2 ORDER BY id_historico"
        ).fetchall()
    assert history[-1]["status"] == "Concluída"


def test_replenishment_backup_permissions_and_health(application):
    admin = application.test_client()
    register(admin)
    invalid_customer = request_with_csrf(
        admin, "POST", "/api/clientes", {"nome": "A", "telefone": "telefone"}
    )
    assert invalid_customer.status_code == 400
    valid_customer = request_with_csrf(
        admin, "POST", "/api/clientes", {"nome": "Cliente Novo", "telefone": "+55 81 99999-1234"}
    )
    assert valid_customer.status_code == 201
    replenish = request_with_csrf(admin, "POST", "/api/componentes/1/repor", {"quantidade": 3})
    assert replenish.status_code == 200
    assert replenish.get_json()["estoque"] == 9
    invalid = request_with_csrf(admin, "POST", "/api/componentes/1/repor", {"quantidade": 0})
    assert invalid.status_code == 400

    backup = admin.get("/api/admin/backup")
    assert backup.status_code == 200
    assert "schema_version" in backup.get_json()
    assert all("senha_hash" not in row for row in backup.get_json()["Usuario"])

    customer = application.test_client()
    register(customer, "Conta Cliente", "backup@example.test")
    assert customer.get("/api/admin/backup").status_code == 403
    assert request_with_csrf(
        customer, "POST", "/api/clientes", {"nome": "Não autorizado"}
    ).status_code == 403

    health = admin.get("/healthz")
    assert health.status_code == 200
    assert health.get_json() == {"database": "ok", "status": "ok"}


def test_csrf_required_and_security_headers(application):
    client = application.test_client()
    missing_token = client.post("/api/cadastro", json={
        "nome": "Conta de Teste",
        "email": "csrf@example.test",
        "senha": "senha123",
    })
    assert missing_token.status_code == 403
    response = client.get("/api/csrf")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response.headers
    assert "HttpOnly" in response.headers["Set-Cookie"]
    assert "SameSite=Lax" in response.headers["Set-Cookie"]


def test_existing_database_migrates_without_losing_seeded_rows(tmp_path, monkeypatch):
    database = tmp_path / "legacy.db"
    repository = Path(__file__).resolve().parents[1]
    connection = sqlite3.connect(database)
    connection.executescript((repository / "schema.sql").read_text(encoding="utf-8"))
    connection.executescript((repository / "seed.sql").read_text(encoding="utf-8"))
    connection.execute(
        "INSERT INTO Usuario (nome,email,senha_hash,perfil) VALUES (?,?,?,?)",
        ("Conta Legada", "legacy@example.test", "hash-existente", "Cliente"),
    )
    original_projects = connection.execute("SELECT COUNT(*) FROM Projeto").fetchone()[0]
    original_user = connection.execute(
        "SELECT id_usuario,email,senha_hash FROM Usuario WHERE email='legacy@example.test'"
    ).fetchone()
    connection.commit()
    connection.close()

    monkeypatch.setenv("AUTOTECH_DB", str(database))
    application = create_app()
    with application.app_context():
        migrated = get_db()
        assert migrated.execute("SELECT COUNT(*) FROM Projeto").fetchone()[0] == original_projects
        assert migrated.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] == 2
        migrated_user = migrated.execute(
            "SELECT id_usuario,email,senha_hash,id_cliente,id_profissional FROM Usuario WHERE email=?",
            ("legacy@example.test",),
        ).fetchone()
        assert tuple(migrated_user[:3]) == original_user
        assert migrated_user["id_cliente"] is None
        assert migrated_user["id_profissional"] is None
        columns = {row["name"] for row in migrated.execute("PRAGMA table_info(Componente)")}
        assert {"preco", "estoque_minimo"} <= columns
        assert migrated.execute("SELECT COUNT(*) FROM Avaliacao").fetchone()[0] == 0


def test_production_requires_secret_and_sets_secure_cookie(monkeypatch, tmp_path):
    monkeypatch.setenv("AUTOTECH_ENV", "production")
    monkeypatch.delenv("AUTOTECH_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="AUTOTECH_SECRET"):
        create_app()

    monkeypatch.setenv("AUTOTECH_SECRET", "   ")
    with pytest.raises(RuntimeError, match="AUTOTECH_SECRET"):
        create_app()

    monkeypatch.setenv("AUTOTECH_SECRET", "test-secret-only")
    monkeypatch.setenv("AUTOTECH_DB", str(tmp_path / "production.db"))
    application = create_app()
    response = application.test_client().get("/api/csrf")
    assert "Secure" in response.headers["Set-Cookie"]
