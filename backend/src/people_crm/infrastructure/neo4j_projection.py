from datetime import UTC, datetime
from typing import Any

try:
    from neo4j import Driver, GraphDatabase
except ModuleNotFoundError:  # Optional for SQLite/unit-test environments.
    Driver = Any  # type: ignore[misc,assignment]
    GraphDatabase = None
from sqlalchemy import select

from people_crm.infrastructure.postgres import AssertionRecord, OutboxEventRecord


class Neo4jProjector:
    """Idempotent projection adapter for approved graph facts."""

    def __init__(self, uri: str, user: str, password: str) -> None:
        if GraphDatabase is None:
            raise RuntimeError("neo4j package is required to create a Neo4j projector")
        self.driver: Driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self) -> None:
        self.driver.close()

    def project_assertion(self, payload: dict[str, Any]) -> None:
        query = """
        MERGE (s:Entity {id: $subject_id})
        MERGE (o:Entity {id: $object_id})
        MERGE (a:RelationshipAssertion {id: $assertion_id})
        SET a.predicate = $predicate, a.status = $status, a.projection_version = $projection_version
        MERGE (s)-[:SUBJECT_OF]->(a)
        MERGE (a)-[:OBJECT_OF]->(o)
        """
        with self.driver.session() as session:
            session.run(query, **payload).consume()


class OutboxProjector:
    """Small idempotent worker: PostgreSQL event state is authoritative."""

    def __init__(self, session_factory, projector: Neo4jProjector) -> None:
        self.sessions = session_factory
        self.projector = projector

    def process_once(self, limit: int = 50) -> int:
        processed = 0
        with self.sessions.begin() as session:
            events = session.scalars(
                select(OutboxEventRecord).where(OutboxEventRecord.processed_at.is_(None)).order_by(OutboxEventRecord.id).limit(limit)
            ).all()
            for event in events:
                assertion = session.get(AssertionRecord, event.aggregate_id)
                if (assertion is None or event.event_type != "assertion.reviewed.v1"
                        or assertion.status != "user_confirmed"):
                    event.processed_at = datetime.now(UTC)
                    processed += 1
                    continue
                self.projector.project_assertion({
                    "subject_id": str(assertion.subject_id), "object_id": str(assertion.object_id),
                    "assertion_id": str(assertion.id), "predicate": assertion.relation_type,
                    "status": assertion.status, "projection_version": str(event.id),
                })
                event.processed_at = datetime.now(UTC)
                processed += 1
        return processed
