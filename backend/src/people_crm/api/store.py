from datetime import UTC, datetime
from uuid import UUID, uuid4

from people_crm.config import settings
from people_crm.domain.ingestion import EvidenceCandidate, validate_evidence
from people_crm.domain.models import (
    AssertionOrigin,
    Entity,
    EntityType,
    RelationshipAssertion,
    VerificationStatus,
)
from people_crm.infrastructure.postgres import (
    AssertionRecord,
    EntityRecord,
    EvidenceRecord,
    OutboxEventRecord,
    SourceRecord,
    SourceVersionRecord,
    make_session_factory,
)


class DevStore:
    """Temporary vertical-slice store for the local test console."""

    def __init__(self) -> None:
        self.sessions = make_session_factory(settings.postgres_dsn)
        self.sources: dict[UUID, dict] = {}
        self.versions: dict[UUID, dict] = {}
        self.evidence: dict[UUID, dict] = {}
        self.entities: dict[UUID, Entity] = {}
        self.assertions: dict[UUID, dict] = {}

    def now(self) -> datetime:
        return datetime.now(UTC)

    def add_source(self, data: dict) -> dict:
        item = {"id": uuid4(), "created_at": self.now(), **data}
        with self.sessions.begin() as session:
            session.add(SourceRecord(id=item["id"], kind=item["kind"], title=item["title"],
                                     original_url=item.get("original_url"), permission_basis=item["permission_basis"]))
        self.sources[item["id"]] = item
        return item

    def add_version(self, source_id: UUID, media_type: str, content: str) -> dict:
        if source_id not in self.sources:
            raise KeyError("source not found")
        item = {"id": uuid4(), "source_id": source_id, "media_type": media_type,
                "content": content, "created_at": self.now(), "availability": "ready"}
        with self.sessions.begin() as session:
            session.add(SourceVersionRecord(id=item["id"], source_id=source_id, media_type=media_type,
                                            content=content, byte_size=len(content.encode("utf-8"))))
        self.versions[item["id"]] = item
        return item

    def add_evidence(self, source_version_id: UUID, quote: str, start: int, end: int) -> dict:
        version = self.versions.get(source_version_id)
        if version is None:
            raise KeyError("source version not found")
        candidate = EvidenceCandidate(source_version_id, quote, start, end)
        validate_evidence(version["content"], candidate)
        item = {"id": candidate.id, "source_version_id": source_version_id, "quote": quote,
                "start_offset": start, "end_offset": end, "quote_sha256": candidate.quote_sha256,
                "verification_status": "verified", "created_at": self.now()}
        with self.sessions.begin() as session:
            session.add(EvidenceRecord(id=item["id"], source_version_id=source_version_id, quote=quote,
                                       locator={"start": start, "end": end}, quote_sha256=item["quote_sha256"],
                                       verification_status="verified"))
        self.evidence[item["id"]] = item
        return item

    def add_entity(self, entity_type: str, name: str) -> Entity:
        entity = Entity(name, EntityType(entity_type), uuid4())
        with self.sessions.begin() as session:
            session.add(EntityRecord(id=entity.id, entity_type=entity.entity_type.value,
                                     canonical_name=entity.canonical_name))
        self.entities[entity.id] = entity
        return entity

    def add_assertion(self, data: dict) -> dict:
        if data["subject_id"] not in self.entities or data["object_id"] not in self.entities:
            raise KeyError("entity not found")
        for evidence_id in data["evidence_ids"]:
            if evidence_id not in self.evidence:
                raise KeyError("evidence not found")
        assertion = RelationshipAssertion(data["subject_id"], data["object_id"], data["relation_type"], AssertionOrigin.USER_CONFIRMED,
                                          valid_from=data.get("valid_from"), valid_to=data.get("valid_to"))
        item = {"id": assertion.id, **data, "status": VerificationStatus.PROPOSED, "publication_status": "pending_review", "created_at": self.now()}
        with self.sessions.begin() as session:
            session.add(AssertionRecord(id=assertion.id, subject_id=assertion.subject_id, object_id=assertion.object_id,
                                        relation_type=assertion.relation_type, origin=assertion.origin.value,
                                        status=assertion.status.value, valid_from=assertion.valid_from,
                                        valid_to=assertion.valid_to))
            session.add(OutboxEventRecord(id=uuid4(), event_type="assertion.proposed.v1",
                                          aggregate_id=assertion.id, payload={"assertion_id": str(assertion.id)}))
        return item


store = DevStore()
