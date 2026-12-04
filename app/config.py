import os
import secrets


def load_config():
    environment = os.environ.get("AUTOTECH_ENV", "development")
    secret = os.environ.get("AUTOTECH_SECRET")
    if environment == "production" and (not secret or not secret.strip()):
        raise RuntimeError("AUTOTECH_SECRET é obrigatório quando AUTOTECH_ENV=production.")
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return {
        "SECRET_KEY": secret or secrets.token_hex(32),
        "DATABASE": os.environ.get("AUTOTECH_DB", os.path.join(base, "autotech.db")),
        "ENVIRONMENT": environment,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": environment == "production",
    }
