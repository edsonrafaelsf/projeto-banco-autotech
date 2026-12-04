import os
import re
import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA busy_timeout = 10000")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def rows(sql, args=()):
    return [dict(row) for row in get_db().execute(sql, args).fetchall()]


def init_db(app):
    database = app.config["DATABASE"]
    os.makedirs(os.path.dirname(database) or ".", exist_ok=True)
    connection = sqlite3.connect(database, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    migrations_dir = os.path.join(base, "migrations")
    try:
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        is_new = not tables
        if "schema_version" not in tables and not is_new:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "CREATE TABLE schema_version (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            )
            connection.execute("INSERT INTO schema_version (version) VALUES (1)")
            connection.commit()
        for filename in sorted(os.listdir(migrations_dir)):
            match = re.match(r"^(\d{3})_.*\.sql$", filename)
            if not match:
                continue
            version = int(match.group(1))
            has_version = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'"
            ).fetchone()
            current = (connection.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] or 0
                       if has_version else 0)
            if version <= current:
                continue
            with open(os.path.join(migrations_dir, filename), encoding="utf-8") as migration:
                script = migration.read()
            connection.executescript(
                "BEGIN IMMEDIATE;\n" + script +
                "\nINSERT INTO schema_version (version) VALUES (%d);\nCOMMIT;" % version
            )
        if is_new:
            with open(os.path.join(base, "seed.sql"), encoding="utf-8") as seed:
                script = seed.read()
            connection.executescript(
                "BEGIN IMMEDIATE;\n" + script +
                "\nUPDATE Projeto SET data_atualizacao = COALESCE(data_atualizacao, data_criacao, CURRENT_TIMESTAMP);\nCOMMIT;"
            )
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
