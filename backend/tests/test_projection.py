from pathlib import Path
from unittest.mock import Mock

from sqlalchemy import create_engine

from people_crm.api.store import Store
from people_crm.infrastructure.neo4j_projection import OutboxProjector
from people_crm.infrastructure.postgres import Base


def test_only_approved_assertions_are_projected(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'projection.db'}"
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    store = Store(database_url)
    source = store.add_source({"kind": "manual_text", "title": "Note", "permission_basis": "owned"})
    version = store.add_version(source["id"], "text/plain", "A B")
    evidence = store.add_evidence(version["id"], "A B", 0, 3)
    a = store.add_entity("Person", "A")
    b = store.add_entity("Organization", "B")
    assertion = store.add_assertion({"subject_id": a.id, "object_id": b.id, "relation_type": "RELATED_TO",
                                     "evidence_ids": [evidence["id"]]})
    store.review_assertion(assertion["id"], "approve", "confirmed", "proposed")
    projector = Mock()
    worker = OutboxProjector(store.sessions, projector)
    assert worker.process_once() == 2
    assert projector.project_assertion.call_count == 1
    assert projector.project_assertion.call_args.args[0]["status"] == "user_confirmed"
