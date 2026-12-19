"""Shared fixtures. The database is a throwaway SQLite file, created before the app is imported."""
import os
import tempfile

os.environ["BEDROCK_DB_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import app  # noqa: E402
from bedrock.database import SessionLocal  # noqa: E402
from bedrock.models import User  # noqa: E402
from bedrock.security import hash_password  # noqa: E402

PASSWORD = "correct-horse"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture(scope="session")
def make_user(client):
    """make_user(email, role) -> auth headers for a newly registered customer-side user."""
    def make(email, role):
        body = {"email": email, "password": PASSWORD, "role": role}
        assert client.post("/auth/register", json=body).status_code == 201
        token = client.post("/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
        return bearer(token)
    return make


@pytest.fixture(scope="session")
def make_pro(client):
    """make_pro(email, category) -> auth headers for a user registered in the professional workspace."""
    def make(email, category):
        body = {"email": email, "password": PASSWORD, "workspace": "professional", "category": category}
        assert client.post("/auth/register", json=body).status_code == 201
        token = client.post("/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
        return bearer(token)
    return make


@pytest.fixture
def admin_headers(client):
    """Administrators cannot self-register, so the row is inserted directly (once)."""
    login = {"email": "adm@x.com", "password": PASSWORD}
    response = client.post("/auth/login", json=login)
    if response.status_code != 200:
        with SessionLocal() as db:
            db.add(User(email="adm@x.com", pw=hash_password(PASSWORD), role="administrator"))
            db.commit()
        response = client.post("/auth/login", json=login)
    return bearer(response.json()["access_token"])


@pytest.fixture(autouse=True)
def clear_auth_rate_limits_between_tests():
    from bedrock.rate_limit import reset_rate_limits_for_tests
    reset_rate_limits_for_tests()
    yield
    reset_rate_limits_for_tests()
