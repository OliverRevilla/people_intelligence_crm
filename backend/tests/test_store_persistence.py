from pathlib import Path
from uuid import UUID

from sqlalchemy import create_engine, select

from people_crm.api.store import Store
from people_crm.infrastructure.postgres import AuditEventRecord, Base


def make_store(tmp_path: Path) -> Store:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'test.db'}"
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return Store(database_url)


def test_core_flow_survives_new_store_instance(tmp_path: Path) -> None:
    first = make_store(tmp_path)
    source = first.add_source({"kind": "manual_text", "title": "Meeting", "permission_basis": "owned"})
    version = first.add_version(source["id"], "text/plain", "Ana trabaja en Acme.")
    evidence = first.add_evidence(version["id"], "Ana trabaja en Acme.", 0, 20)
    person = first.add_entity("Person", "Ana")
    organization = first.add_entity("Organization", "Acme")
    assertion = first.add_assertion({"subject_id": person.id, "object_id": organization.id,
                                     "relation_type": "WORKS_FOR", "evidence_ids": [evidence["id"]]})

    second = make_store(tmp_path)
    assert len(second.list_entities()) == 2
    assert second.list_assertions()[0]["id"] == assertion["id"]
    with second.sessions() as session:
        assert len(session.scalars(select(AuditEventRecord)).all()) >= 5
    reviewed = second.review_assertion(UUID(str(assertion["id"])), "approve", "verified", "proposed")
    assert reviewed["status"] == "user_confirmed"


def test_review_is_optimistic_concurrency_safe(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    source = store.add_source({"kind": "manual_text", "title": "Note", "permission_basis": "owned"})
    version = store.add_version(source["id"], "text/plain", "A B")
    evidence = store.add_evidence(version["id"], "A B", 0, 3)
    a = store.add_entity("Person", "A")
    b = store.add_entity("Organization", "B")
    assertion = store.add_assertion({"subject_id": a.id, "object_id": b.id, "relation_type": "RELATED_TO",
                                     "evidence_ids": [evidence["id"]]})
    store.review_assertion(assertion["id"], "reject", "not enough evidence", "proposed")
    try:
        store.review_assertion(assertion["id"], "approve", "stale", "proposed")
    except ValueError as exc:
        assert "changed" in str(exc)
    else:
        raise AssertionError("stale review must be rejected")
