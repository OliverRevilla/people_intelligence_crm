from typing import Any

from neo4j import Driver, GraphDatabase


class Neo4jProjector:
    """Idempotent projection adapter for approved graph facts."""

    def __init__(self, uri: str, user: str, password: str) -> None:
        self.driver: Driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self) -> None:
        self.driver.close()

    def project_assertion(self, payload: dict[str, Any]) -> None:
        query = """
        MERGE (s:Entity {id: $subject_id})
        MERGE (o:Entity {id: $object_id})
        MERGE (a:RelationshipAssertion {id: $assertion_id})
        SET a.predicate = $predicate, a.status = $status
        MERGE (s)-[:SUBJECT_OF]->(a)
        MERGE (a)-[:OBJECT_OF]->(o)
        """
        with self.driver.session() as session:
            session.run(query, **payload).consume()
