"""Validated application configuration. Secrets are supplied only through the environment."""
import os
import secrets
from urllib.parse import urlsplit


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _csv(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


ENVIRONMENT = os.environ.get("BEDROCK_ENV", "development").strip().lower()
if ENVIRONMENT not in {"development", "test", "staging", "production"}:
    raise RuntimeError("BEDROCK_ENV must be development, test, staging, or production.")
IS_PRODUCTION = ENVIRONMENT == "production"
SECRET = os.environ.get("BEDROCK_JWT_SECRET", "")
if not SECRET:
    if IS_PRODUCTION:
        raise RuntimeError("BEDROCK_JWT_SECRET must be explicitly configured in production.")
    SECRET = secrets.token_urlsafe(48)
if IS_PRODUCTION and len(SECRET) < 32:
    raise RuntimeError("BEDROCK_JWT_SECRET must be at least 32 characters in production.")

DB_URL = os.environ.get("BEDROCK_DB_URL", "sqlite:///./bedrock.db").strip()
# Render and some providers still expose postgres:// URLs; normalize to psycopg v3.
if DB_URL.startswith("postgres://"):
    DB_URL = "postgresql+psycopg://" + DB_URL[len("postgres://"):]
elif DB_URL.startswith("postgresql://") and "+" not in DB_URL.split(":", 1)[0]:
    DB_URL = "postgresql+psycopg://" + DB_URL[len("postgresql://"):]

DB_ENCRYPTION_MODE = os.environ.get("BEDROCK_DB_ENCRYPTION", "off").strip().lower()
DB_ENCRYPTION_KEY = os.environ.get("BEDROCK_DB_ENCRYPTION_KEY", "")
if DB_ENCRYPTION_MODE not in {"off", "sqlcipher"}:
    raise RuntimeError("BEDROCK_DB_ENCRYPTION must be either 'off' or 'sqlcipher'.")
if DB_ENCRYPTION_MODE == "sqlcipher":
    if not DB_URL.startswith("sqlite"):
        raise RuntimeError("SQLCipher applies only to SQLite. Use provider-managed encryption at rest for PostgreSQL.")
    if len(DB_ENCRYPTION_KEY) < 32:
        raise RuntimeError("BEDROCK_DB_ENCRYPTION_KEY must be at least 32 characters when SQLCipher is enabled.")
if IS_PRODUCTION and DB_URL.startswith("sqlite") and DB_ENCRYPTION_MODE != "sqlcipher":
    raise RuntimeError("Production SQLite requires SQLCipher. Prefer managed PostgreSQL for hosted deployments.")
if IS_PRODUCTION and not DB_URL.startswith("postgresql+psycopg://"):
    raise RuntimeError("Production requires PostgreSQL using the psycopg driver.")

CORS_ORIGINS = _csv("BEDROCK_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
ALLOWED_HOSTS = _csv("BEDROCK_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")
if IS_PRODUCTION:
    if not CORS_ORIGINS or "*" in CORS_ORIGINS:
        raise RuntimeError("Production BEDROCK_CORS_ORIGINS must list exact trusted frontend origins; wildcards are forbidden.")
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
        raise RuntimeError("Production BEDROCK_ALLOWED_HOSTS must list exact API hostnames; wildcards are forbidden.")
    if any(urlsplit(origin).scheme != "https" or not urlsplit(origin).netloc for origin in CORS_ORIGINS):
        raise RuntimeError("Production CORS origins must be exact HTTPS origins.")

TOKEN_LIFETIME_SECONDS = 3600
FRONTEND_URL = os.environ.get("BEDROCK_FRONTEND_URL", "http://localhost:5173").rstrip("/")
if IS_PRODUCTION and (urlsplit(FRONTEND_URL).scheme != "https" or not urlsplit(FRONTEND_URL).netloc):
    raise RuntimeError("Production BEDROCK_FRONTEND_URL must be an HTTPS origin.")
SMTP_HOST = os.environ.get("BEDROCK_SMTP_HOST", "").strip()
SMTP_PORT = int(os.environ.get("BEDROCK_SMTP_PORT", "587"))
SMTP_USER = os.environ.get("BEDROCK_SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("BEDROCK_SMTP_PASSWORD", "")
SMTP_FROM = os.environ.get("BEDROCK_SMTP_FROM", SMTP_USER)
SMTP_STARTTLS = _env_bool("BEDROCK_SMTP_STARTTLS", True)
SMTP_SSL = _env_bool("BEDROCK_SMTP_SSL", False)
if not 1 <= SMTP_PORT <= 65535:
    raise RuntimeError("BEDROCK_SMTP_PORT must be between 1 and 65535.")
if SMTP_SSL and SMTP_STARTTLS:
    raise RuntimeError("Choose either BEDROCK_SMTP_SSL or BEDROCK_SMTP_STARTTLS, not both.")
