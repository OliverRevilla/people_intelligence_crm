"""Non-overlapping QA coverage for pipeline durability and capability enforcement.

The permission tests are strict xfails until route-level capability dependencies
are wired. Keeping them in the suite makes the security gap visible without
claiming that authentication alone is authorization.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select

from people_crm.api import graph as graph_api
from people_crm.api import research as research_api
from people_crm.api import routes as routes_api
from people_crm.api.store import Store
from people_crm.domain.research import ResearchRequest, ResearchStatus
from people_crm.identity_access.auth import Actor, get_current_actor, require_csrf
from people_crm.infrastructure.neo4j_projection import OutboxProjector
from people_crm.infrastructure.postgres import (
    AssertionRecord,
    AuditEventRecord,
    Base,
    OutboxEventRecord,
)
from people_crm.infrastructure.research_jobs import LocalResearchJobRepository
from people_crm.main import app
from people_crm.services.research import ResearchService


def make_store(tmp_path: Path) -> Store:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'pipeline.db'}"
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return Store(database_url)


def make_assertion_with_reviewed_outbox(store: Store) -> dict:
    source = store.add_source({"kind": "manual_text", "title": "QA note", "permission_basis": "owned"})
    version = store.add_version(source["id"], "text/plain", "A B")
    evidence = store.add_evidence(version["id"], "A B", 0, 3)
    person = store.add_entity("Person", "A")
    organization = store.add_entity("Organization", "B")
    assertion = store.add_assertion(
        {
            "subject_id": person.id,
            "object_id": organization.id,
            "relation_type": "RELATED_TO",
            "evidence_ids": [evidence["id"]],
        }
    )
    store.review_assertion(assertion["id"], "approve", "QA confirmed", "proposed")
    return assertion


def test_ingestion_contract_records_permission_audit_and_outbox_payload(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    assertion = make_assertion_with_reviewed_outbox(store)

    with store.sessions() as session:
        source_audit = session.scalar(
            select(AuditEventRecord).where(AuditEventRecord.action == "source.created")
        )
        events = session.scalars(
            select(OutboxEventRecord).where(OutboxEventRecord.aggregate_id == assertion["id"])
        ).all()

    assert source_audit is not None
    assert source_audit.reason == "owned"
    assert {event.event_type for event in events} == {"assertion.proposed.v1", "assertion.reviewed.v1"}
    assert {event.payload["status"] for event in events} == {"proposed", "user_confirmed"}


def test_projection_failure_rolls_back_event_claim(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    make_assertion_with_reviewed_outbox(store)
    projector = Mock()
    projector.project_assertion.side_effect = RuntimeError("neo4j unavailable")
    worker = OutboxProjector(store.sessions, projector)

    with pytest.raises(RuntimeError, match="neo4j unavailable"):
        worker.process_once()

    with store.sessions() as session:
        pending = session.scalars(
            select(OutboxEventRecord).where(OutboxEventRecord.processed_at.is_(None))
        ).all()
    assert len(pending) == 2


def test_research_repository_recovers_interrupted_jobs_as_queued(tmp_path: Path) -> None:
    repository = LocalResearchJobRepository(tmp_path / "jobs.json")
    running = ResearchService(repository, Mock()).create(ResearchRequest("running"))
    running.status = ResearchStatus.RUNNING
    repository.save(running)
    cancel_requested = ResearchService(repository, Mock()).create(ResearchRequest("cancel"))
    cancel_requested.status = ResearchStatus.CANCEL_REQUESTED
    repository.save(cancel_requested)

    recovered = LocalResearchJobRepository(tmp_path / "jobs.json")

    assert recovered.get(running.id).status == ResearchStatus.QUEUED
    assert recovered.get(running.id).error == "Recovered after process restart"
    assert recovered.get(cancel_requested.id).status == ResearchStatus.QUEUED
    assert recovered.get(cancel_requested.id).error == "Recovered after process restart"


def test_research_adapter_failure_is_sanitized_in_job_contract(tmp_path: Path) -> None:
    secret = "provider-secret-should-not-escape"

    class FailingAdapter:
        async def execute(self, _query, _control):
            raise RuntimeError(f"provider failed with {secret}")

    async def scenario() -> ResearchStatus:
        service = ResearchService(LocalResearchJobRepository(tmp_path / "jobs.json"), FailingAdapter())
        job = service.create(ResearchRequest("failure"))
        service.start(job)
        await service._tasks[job.id]
        persisted = service.get(job.id)
        assert persisted is not None
        assert secret not in (persisted.error or "")
        assert persisted.error == "Research adapter failed"
        return persisted.status

    assert asyncio.run(scenario()) == ResearchStatus.FAILED


def test_approved_projection_payload_has_stable_publication_contract(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    assertion = make_assertion_with_reviewed_outbox(store)
    projector = Mock()
    worker = OutboxProjector(store.sessions, projector)

    assert worker.process_once() == 2
    payload = projector.project_assertion.call_args.args[0]

    assert payload == {
        "subject_id": str(assertion["subject_id"]),
        "object_id": str(assertion["object_id"]),
        "assertion_id": str(assertion["id"]),
        "predicate": "RELATED_TO",
        "status": "user_confirmed",
        "projection_version": payload["projection_version"],
    }
    with store.sessions() as session:
        record = session.get(AssertionRecord, assertion["id"])
        assert record is not None and record.status == "user_confirmed"


@pytest.mark.xfail(strict=True, reason="Route capabilities are declared but not enforced yet")
@pytest.mark.parametrize(
    ("path", "permission"),
    [
        ("/api/v1/entities", "graph:read"),
        ("/api/v1/graph", "graph:read"),
        ("/api/v1/researches", "investigation:read"),
    ],
)
def test_read_routes_enforce_actor_capability(
    path: str,
    permission: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    restricted_actor = Actor("limited", "limited", frozenset())
    monkeypatch.setattr(routes_api.store, "list_entities", list)
    monkeypatch.setattr(graph_api.store, "list_entities", list)
    monkeypatch.setattr(graph_api.store, "list_assertions", list)
    monkeypatch.setattr(research_api.research_service, "list", list)
    app.dependency_overrides[get_current_actor] = lambda: restricted_actor
    try:
        response = TestClient(app).get(path)
    finally:
        app.dependency_overrides.clear()

    assert permission not in restricted_actor.permissions
    assert response.status_code == 403


@pytest.mark.xfail(strict=True, reason="Route capabilities are declared but not enforced yet")
def test_write_route_enforces_actor_capability(monkeypatch: pytest.MonkeyPatch) -> None:
    restricted_actor = Actor("limited", "limited", frozenset())
    monkeypatch.setattr(routes_api.store, "add_source", lambda _payload: {"id": "source"})
    app.dependency_overrides[require_csrf] = lambda: restricted_actor
    try:
        response = TestClient(app).post(
            "/api/v1/sources",
            json={"kind": "manual_text", "title": "QA", "permission_basis": "owned"},
        )
    finally:
        app.dependency_overrides.clear()

    assert "source:write" not in restricted_actor.permissions
    assert response.status_code == 403
