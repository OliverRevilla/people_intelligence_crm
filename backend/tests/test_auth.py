from fastapi.testclient import TestClient

from people_crm.config import settings
from people_crm.main import app


def login(client: TestClient) -> str:
    response = client.post("/api/v1/auth/login", json={"username": "owner", "password": "correct horse"})
    assert response.status_code == 200
    return response.json()["csrf_token"]


def test_protected_route_requires_session() -> None:
    response = TestClient(app).get("/api/v1/entities")
    assert response.status_code == 401


def test_login_sets_opaque_http_only_session_and_csrf_cookie() -> None:
    client = TestClient(app)
    response = client.post("/api/v1/auth/login", json={"username": "owner", "password": "correct horse"})
    assert response.status_code == 200
    assert "people_crm_session" in response.cookies
    assert "people_crm_csrf" in response.cookies
    assert "HttpOnly" in response.headers["set-cookie"]
    assert response.json()["actor"]["id"] == "owner"


def test_session_and_logout_require_csrf_for_mutation() -> None:
    client = TestClient(app)
    csrf = login(client)
    assert client.get("/api/v1/auth/session").status_code == 200

    without_csrf = client.post("/api/v1/auth/logout")
    assert without_csrf.status_code == 403

    logout = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/session").status_code == 401


def test_mutation_rejects_missing_or_invalid_csrf() -> None:
    client = TestClient(app)
    csrf = login(client)
    payload = {"credentials": {"UNSAFE_KEY": "value"}}
    path = "/api/v1/settings/providers/unknown/credentials"
    assert client.post(path, json=payload).status_code == 403
    assert client.post(path, json=payload, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert client.post(path, json=payload, headers={"X-CSRF-Token": csrf}).status_code == 404


def test_invalid_credentials_are_rejected_and_unconfigured_login_is_unavailable(monkeypatch) -> None:
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "owner", "password": "wrong"}).status_code == 401
    monkeypatch.setattr(settings, "auth_username", None)
    monkeypatch.setattr(settings, "auth_password_hash", None)
    assert client.post("/api/v1/auth/login", json={"username": "owner", "password": "correct horse"}).status_code == 503
