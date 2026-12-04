import logging
import os
import secrets

from flask import Flask, current_app, jsonify, request, send_from_directory, session
from werkzeug.exceptions import HTTPException

from app.config import load_config
from app.db import close_db, get_db, init_db
from app.validation import APIError


def create_app():
    base = os.path.dirname(os.path.dirname(__file__))
    application = Flask(__name__, static_folder=os.path.join(base, "static"))
    application.config.update(load_config())
    logging.basicConfig(level=logging.INFO)

    from app.admin import bp as admin_bp
    from app.auth import bp as auth_bp
    from app.cerebro import bp as cerebro_bp
    from app.projetos import bp as projetos_bp

    application.register_blueprint(auth_bp)
    application.register_blueprint(admin_bp)
    application.register_blueprint(projetos_bp)
    application.register_blueprint(cerebro_bp)
    application.teardown_appcontext(close_db)
    init_db(application)

    @application.before_request
    def protect_state_changes():
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            expected = session.get("_csrf_token")
            supplied = request.headers.get("X-CSRF-Token", "")
            if not expected or not secrets.compare_digest(expected, supplied):
                raise APIError("Token CSRF ausente ou inválido.", 403)

    @application.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; "
            "style-src 'self' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; "
            "connect-src 'self' https://api.anthropic.com; base-uri 'self'; frame-ancestors 'none'"
        )
        return response

    @application.errorhandler(APIError)
    def handle_api_error(error):
        return jsonify(erro=error.message), error.status

    @application.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify(erro=error.description), error.code

    @application.errorhandler(Exception)
    def handle_unexpected_error(error):
        current_app.logger.exception("Erro interno ao processar a requisição", exc_info=error)
        return jsonify(erro="Erro interno do servidor."), 500

    @application.get("/")
    def index():
        return send_from_directory(application.static_folder, "index.html")

    @application.get("/healthz")
    def healthz():
        try:
            get_db().execute("SELECT 1").fetchone()
            return jsonify(status="ok", database="ok")
        except Exception:
            current_app.logger.exception("Verificação de saúde do banco falhou")
            return jsonify(erro="Banco de dados indisponível."), 503

    @application.get("/api/csrf")
    def csrf_token():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_urlsafe(32)
        return jsonify(csrf_token=session["_csrf_token"])

    return application


def __getattr__(name):
    if name == "app":
        global app
        app = create_app()
        return app
    raise AttributeError("module %r has no attribute %r" % (__name__, name))
