import os

# Тесты работают в отдельной базе в памяти и не трогают vitalis.db.
os.environ.update(VITALIS_DATABASE_URL="sqlite://", VITALIS_SECRET_KEY="test-only-key",
                  VITALIS_ADMIN_EMAIL="admin@example.com", VITALIS_ADMIN_PASSWORD="test-admin-pass")

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as test_client:
        yield test_client


def login(client, email, password):
    r = client.post("/api/auth/token", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def user(client):
    client.post("/api/auth/register", json={"name": "Тест", "email": "user@example.com", "password": "password1"})
    return login(client, "user@example.com", "password1")


@pytest.fixture
def other(client):
    client.post("/api/auth/register", json={"name": "Другой", "email": "other@example.com", "password": "password2"})
    return login(client, "other@example.com", "password2")


@pytest.fixture
def admin(client):
    return login(client, "admin@example.com", "test-admin-pass")
