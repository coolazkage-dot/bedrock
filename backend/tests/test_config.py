import os
import subprocess
import sys


def run_config(env_overrides):
    env = os.environ.copy()
    for key in ("BEDROCK_ENV", "BEDROCK_JWT_SECRET", "BEDROCK_DB_URL", "BEDROCK_DB_ENCRYPTION",
                "BEDROCK_DB_ENCRYPTION_KEY", "BEDROCK_CORS_ORIGINS", "BEDROCK_ALLOWED_HOSTS"):
        env.pop(key, None)
    env.update(env_overrides)
    return subprocess.run(
        [sys.executable, "-c", "import bedrock.config; print(bedrock.config.DB_URL)"],
        cwd=os.path.dirname(__file__) + "/..", env=env, text=True, capture_output=True,
    )


def test_production_requires_explicit_secrets_and_managed_database():
    result = run_config({"BEDROCK_ENV": "production"})
    assert result.returncode != 0
    assert "must be explicitly configured" in result.stderr


def test_production_accepts_managed_postgres_and_normalizes_url():
    result = run_config({
        "BEDROCK_ENV": "production",
        "BEDROCK_JWT_SECRET": "a" * 48,
        "BEDROCK_DB_URL": "postgres://user:pass@example.internal:5432/bedrock",
        "BEDROCK_CORS_ORIGINS": "https://bedrock-web.onrender.com",
        "BEDROCK_ALLOWED_HOSTS": "bedrock-api.onrender.com",
        "BEDROCK_FRONTEND_URL": "https://bedrock-web.onrender.com",
    })
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().startswith("postgresql+psycopg://")


def test_production_rejects_wildcard_cors():
    result = run_config({
        "BEDROCK_ENV": "production",
        "BEDROCK_JWT_SECRET": "a" * 48,
        "BEDROCK_DB_URL": "postgresql://user:pass@example.internal:5432/bedrock",
        "BEDROCK_CORS_ORIGINS": "*",
        "BEDROCK_ALLOWED_HOSTS": "bedrock-api.onrender.com",
        "BEDROCK_FRONTEND_URL": "https://bedrock-web.onrender.com",
    })
    assert result.returncode != 0
    assert "wildcards are forbidden" in result.stderr
