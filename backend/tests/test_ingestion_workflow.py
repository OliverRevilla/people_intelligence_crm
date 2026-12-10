from pathlib import Path

import pytest
from sqlalchemy import create_engine, select

from people_crm.api.store import Store
from people_crm.infrastructure.postgres import (
    AssertionProvenanceRecord,
    Base,
    ReviewDecisionRecord,
)


def make_store(tmp_path: Path) -> Store:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'workflow.db'}"
    Base.metadata.create_all(create_engine(database_url))
    return Store(database_url)


def test_ingestion_advances_through_review_ready_stages(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    source = store.add_source({"kind": "manual_text", "title": "Note", "permission_basis": "owned"})
    version = store.add_version(source["id"], "text/plain", "Ana trabaja en Acme.")

    run = store.create_ingestion(version["id"], "stage3-v1", "workflow-1")
    assert run["status"] == "queued"
    assert store.advance_ingestion(run["id"])["stage"] == "extracted"
    assert store.advance_ingestion(run["id"])["stage"] == "evidence_ready"
    assert store.advance_ingestion(run["id"])["stage"] == "awaiting_review"
    completed = store.advance_ingestion(run["id"])

    assert completed["status"] == "completed"
    assert completed["stage"] == "completed"
    assert store.create_ingestion(version["id"], "stage3-v1", "workflow-1")["id"] == run["id"]


def test_source_permissions_gate_ingestion(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    source = store.add_source({
        "kind": "manual_text", "title": "Restricted", "permission_basis": "owned",
        "allowed_actions": ["capture"],
    })
    version = store.add_version(source["id"], "text/plain", "content")

    with pytest.raises(PermissionError, match="ingest"):
        store.create_ingestion(version["id"], "stage3-v1")


def test_assertion_provenance_and_review_decision_are_persisted(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    source = store.add_source({"kind": "manual_text", "title": "Evidence", "permission_basis": "owned"})
    version = store.add_version(source["id"], "text/plain", "Ana trabaja en Acme.")
    evidence = store.add_evidence(version["id"], "Ana trabaja en Acme.", 0, 20)
    person = store.add_entity("Person", "Ana")
    organization = store.add_entity("Organization", "Acme")
    run = store.create_ingestion(version["id"], "stage3-v1")
    assertion = store.add_assertion({
        "subject_id": person.id, "object_id": organization.id, "relation_type": "WORKS_FOR",
        "evidence_ids": [evidence["id"]], "ingestion_run_id": run["id"],
    })

    store.review_assertion(assertion["id"], "approve", "confirmed", "proposed")
    listed = next(item for item in store.list_assertions() if item["id"] == assertion["id"])

    assert listed["publication_status"] == "published"
    assert listed["provenance"][0]["source_version_id"] == version["id"]
    with store.sessions() as session:
        assert session.scalar(select(AssertionProvenanceRecord).where(
            AssertionProvenanceRecord.assertion_id == assertion["id"]
        )) is not None
        assert session.scalar(select(ReviewDecisionRecord).where(
            ReviewDecisionRecord.target_id == assertion["id"]
        )) is not None
