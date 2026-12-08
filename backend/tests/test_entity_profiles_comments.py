from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from people_crm.api import profiles
from people_crm.api.store import Store
from people_crm.infrastructure.postgres import Base
from people_crm.main import app


def make_store(tmp_path: Path) -> Store:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'profiles.db'}"
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return Store(database_url)


def login(client: TestClient) -> str:
    response = client.post("/api/v1/auth/login", json={"username": "owner", "password": "correct horse"})
    assert response.status_code == 200
    return response.json()["csrf_token"]


def test_profile_and_comments_contract_is_persistent_and_versioned(tmp_path, monkeypatch):
    local_store = make_store(tmp_path)
    person = local_store.add_entity("Person", "bot-aurora")
    monkeypatch.setattr(profiles, "store", local_store)
    client = TestClient(app)
    csrf = login(client)
    entity_id = str(person.id)

    profile = client.patch(
        f"/api/v1/entities/{entity_id}/profile",
        headers={"X-CSRF-Token": csrf},
        json={"headline": "Research bot", "tags": ["ai", "research"], "confidence": 0.8},
    )
    assert profile.status_code == 200
    assert profile.json()["headline"] == "Research bot"
    assert profile.json()["tags"] == ["ai", "research"]

    first = client.post(
        f"/api/v1/entities/{entity_id}/comments",
        headers={"X-CSRF-Token": csrf},
        json={"author_type": "owner", "body": "Initial review"},
    )
    assert first.status_code == 201
    comment_id = first.json()["comment_id"]
    second = client.post(
        f"/api/v1/entities/{entity_id}/comments",
        headers={"X-CSRF-Token": csrf},
        json={"comment_id": comment_id, "author_type": "agent", "author_id": "research-1", "body": "Updated review"},
    )
    assert second.status_code == 201
    assert second.json()["version"] == 2
    assert second.json()["previous_version_id"] == first.json()["id"]
    comments = client.get(f"/api/v1/entities/{entity_id}/comments")
    assert comments.status_code == 200
    assert [item["version"] for item in comments.json()] == [1, 2]


def test_profile_and_comment_mutations_require_csrf(tmp_path, monkeypatch):
    local_store = make_store(tmp_path)
    person = local_store.add_entity("Person", "bot-cirrus")
    monkeypatch.setattr(profiles, "store", local_store)
    client = TestClient(app)
    login(client)
    entity_id = str(person.id)
    profile_response = client.patch(f"/api/v1/entities/{entity_id}/profile", json={"bio": "x"})
    comment_response = client.post(f"/api/v1/entities/{entity_id}/comments", json={"author_type": "owner", "body": "x"})
    assert profile_response.status_code == 403
    assert comment_response.status_code == 403


def test_profile_validation_and_permissions(tmp_path, monkeypatch):
    local_store = make_store(tmp_path)
    person = local_store.add_entity("Person", "bot-deneb")
    monkeypatch.setattr(profiles, "store", local_store)
    client = TestClient(app)
    csrf = login(client)
    entity_id = str(person.id)
    assert client.patch(f"/api/v1/entities/{entity_id}/profile", headers={"X-CSRF-Token": csrf}, json={"confidence": 2}).status_code == 422
    assert client.post(f"/api/v1/entities/{entity_id}/comments", headers={"X-CSRF-Token": csrf}, json={"author_type": "human", "body": "x"}).status_code == 422
    unknown = str(uuid4())
    assert client.get(f"/api/v1/entities/{unknown}/profile").status_code == 404
    assert client.get(f"/api/v1/entities/{unknown}/comments").status_code == 404
