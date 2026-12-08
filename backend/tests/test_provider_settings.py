from pathlib import Path

from fastapi.testclient import TestClient

from people_crm.api import providers
from people_crm.infrastructure.provider_secrets import LocalEnvSecretStore
from people_crm.main import app


def authenticated_client() -> TestClient:
    client = TestClient(app)
    response = client.post("/api/v1/auth/login", json={"username": "owner", "password": "correct horse"})
    assert response.status_code == 200
    client.headers.update({"X-CSRF-Token": response.json()["csrf_token"]})
    return client


def test_local_secret_store_round_trips_without_plaintext_response(tmp_path: Path) -> None:
    store = LocalEnvSecretStore(tmp_path / ".env.local")
    store.set_many({"BRAVE_SEARCH_API_KEY": "top-secret"})

    assert store.get("BRAVE_SEARCH_API_KEY") == "top-secret"
    assert "top-secret" in (tmp_path / ".env.local").read_text(encoding="utf-8")


def test_provider_credentials_are_allowlisted_and_not_returned(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(providers, "secret_store", LocalEnvSecretStore(tmp_path / ".env.local"))
    response = authenticated_client().post(
        "/api/v1/settings/providers/brave/credentials",
        json={"credentials": {"BRAVE_SEARCH_API_KEY": "top-secret"}},
    )

    assert response.status_code == 200
    assert response.json() == {
        "provider": "brave",
        "configured": True,
        "stored_credentials": ["BRAVE_SEARCH_API_KEY"],
        "secret_policy": "keys are server-side only",
    }
    assert "top-secret" not in response.text


def test_provider_credentials_reject_unknown_names(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(providers, "secret_store", LocalEnvSecretStore(tmp_path / ".env.local"))
    response = authenticated_client().post(
        "/api/v1/settings/providers/brave/credentials",
        json={"credentials": {"UNSAFE_KEY": "top-secret"}},
    )

    assert response.status_code == 422
    assert "top-secret" not in response.text
