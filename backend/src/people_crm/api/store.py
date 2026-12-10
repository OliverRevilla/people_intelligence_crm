from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select

from people_crm.config import settings
from people_crm.domain.ingestion import EvidenceCandidate, content_sha256, validate_evidence
from people_crm.domain.models import AssertionOrigin, Entity, EntityType, RelationshipAssertion
from people_crm.domain.profile_fields import PROFILE_FIELDS, default_sensitivity
from people_crm.infrastructure.postgres import (
    AssertionEvidenceRecord,
    AssertionProvenanceRecord,
    AssertionRecord,
    AuditEventRecord,
    EntityCommentRecord,
    EntityProfileRecord,
    EntityRecord,
    EvidenceRecord,
    IngestionProposalRecord,
    IngestionRunRecord,
    OutboxEventRecord,
    ReviewDecisionRecord,
    SourcePermissionRecord,
    SourceRecord,
    SourceVersionRecord,
    make_session_factory,
)


def _entity_dict(record: EntityRecord) -> dict:
    return {"id": record.id, "entity_type": record.entity_type, "canonical_name": record.canonical_name,
            "created_at": record.created_at}


class Store:
    """Application repository facade. PostgreSQL is the source of truth; no business state is cached."""

    def __init__(self, database_url: str | None = None) -> None:
        self._database_url = database_url or settings.postgres_dsn
        self._sessions = None

    @property
    def sessions(self):
        if self._sessions is None:
            self._sessions = make_session_factory(self._database_url)
        return self._sessions

    def now(self) -> datetime:
        return datetime.now(UTC)

    def add_source(self, data: dict) -> dict:
        item = {"id": uuid4(), "created_at": self.now(), **data}
        allowed_actions = data.get("allowed_actions", ["capture", "ingest", "review", "publish"])
        with self.sessions.begin() as session:
            session.add(SourceRecord(id=item["id"], kind=item["kind"], title=item["title"],
                                     original_url=str(item["original_url"]) if item.get("original_url") else None,
                                     permission_basis=item["permission_basis"], license=item.get("license"),
                                     retention_policy_id=item.get("retention_policy_id")))
            session.add(SourcePermissionRecord(
                id=uuid4(), source_id=item["id"], allowed_actions=allowed_actions,
                expires_at=data.get("permission_expires_at"), granted_by="owner",
            ))
            session.add(AuditEventRecord(id=uuid4(), action="source.created", resource_type="source",
                                         resource_id=item["id"], reason=item["permission_basis"],
                                         audit_metadata={"allowed_actions": allowed_actions}))
        return item

    def list_sources(self) -> list[dict]:
        with self.sessions() as session:
            rows = session.scalars(select(SourceRecord)).all()
            return [{"id": r.id, "kind": r.kind, "title": r.title, "original_url": r.original_url,
                     "permission_basis": r.permission_basis, "license": r.license,
                     "retention_policy_id": r.retention_policy_id, "created_at": r.created_at}
                    for r in rows]

    def get_source_permissions(self, source_id: UUID) -> dict:
        with self.sessions() as session:
            if session.get(SourceRecord, source_id) is None:
                raise KeyError("source not found")
            permission = session.scalar(select(SourcePermissionRecord).where(SourcePermissionRecord.source_id == source_id))
            if permission is None:
                raise KeyError("source permissions not found")
            return {
                "source_id": source_id,
                "allowed_actions": permission.allowed_actions,
                "granted_by": permission.granted_by,
                "permission_expires_at": permission.expires_at,
                "updated_at": permission.updated_at,
            }

    def update_source_permissions(self, source_id: UUID, data: dict) -> dict:
        with self.sessions.begin() as session:
            if session.get(SourceRecord, source_id) is None:
                raise KeyError("source not found")
            permission = session.scalar(select(SourcePermissionRecord).where(SourcePermissionRecord.source_id == source_id))
            if permission is None:
                permission = SourcePermissionRecord(id=uuid4(), source_id=source_id, allowed_actions=[])
                session.add(permission)
            permission.allowed_actions = data["allowed_actions"]
            permission.expires_at = data.get("permission_expires_at")
            session.add(AuditEventRecord(
                id=uuid4(), action="source.permissions.updated", resource_type="source", resource_id=source_id,
                reason="source permission policy updated", audit_metadata={"allowed_actions": permission.allowed_actions},
            ))
            session.flush()
            return {
                "source_id": source_id,
                "allowed_actions": permission.allowed_actions,
                "granted_by": permission.granted_by,
                "permission_expires_at": permission.expires_at,
                "updated_at": permission.updated_at,
            }

    @staticmethod
    def _require_source_permission(session, source_id: UUID, action: str) -> None:
        permission = session.scalar(select(SourcePermissionRecord).where(SourcePermissionRecord.source_id == source_id))
        if permission is None or action not in (permission.allowed_actions or []):
            raise PermissionError(f"source permission does not allow {action}")
        if permission.expires_at is not None and permission.expires_at <= datetime.now(UTC):
            raise PermissionError("source permission has expired")

    def add_version(self, source_id: UUID, media_type: str, content: str) -> dict:
        with self.sessions.begin() as session:
            if session.get(SourceRecord, source_id) is None:
                raise KeyError("source not found")
            self._require_source_permission(session, source_id, "capture")
            item = {"id": uuid4(), "source_id": source_id, "media_type": media_type, "content": content,
                    "content_sha256": content_sha256(content), "created_at": self.now(), "availability": "ready"}
            session.add(SourceVersionRecord(id=item["id"], source_id=source_id, media_type=media_type,
                                            content=content, content_sha256=item["content_sha256"],
                                            byte_size=len(content.encode("utf-8")), extractor_version="manual-v1",
                                            accessed_at=self.now()))
            session.add(AuditEventRecord(id=uuid4(), action="source_version.created", resource_type="source_version",
                                         resource_id=item["id"], reason="captured authorized source version"))
        return item

    def create_ingestion(self, source_version_id: UUID, pipeline_version: str, idempotency_key: str | None = None) -> dict:
        with self.sessions.begin() as session:
            version = session.get(SourceVersionRecord, source_version_id)
            if version is None:
                raise KeyError("source version not found")
            self._require_source_permission(session, version.source_id, "ingest")
            if idempotency_key:
                existing = session.scalar(
                    select(IngestionRunRecord).where(IngestionRunRecord.idempotency_key == idempotency_key)
                )
                if existing is not None:
                    return self._ingestion_dict(existing)
            existing = session.scalar(select(IngestionRunRecord).where(
                IngestionRunRecord.source_version_id == source_version_id,
                IngestionRunRecord.pipeline_version == pipeline_version,
                IngestionRunRecord.status.in_(["queued", "running", "awaiting_review", "completed"]),
            ))
            if existing is not None:
                return self._ingestion_dict(existing)
            run = IngestionRunRecord(
                id=uuid4(), source_version_id=source_version_id, pipeline_version=pipeline_version,
                status="queued", stage="registered", counts={}, checkpoint={"stage": "registered"},
                idempotency_key=idempotency_key,
            )
            session.add(run)
            session.add(AuditEventRecord(
                id=uuid4(), action="ingestion.created", resource_type="ingestion_run", resource_id=run.id,
                reason="ingestion queued for authorized source version",
            ))
            session.flush()
            return self._ingestion_dict(run)

    @staticmethod
    def _ingestion_dict(run: IngestionRunRecord) -> dict:
        return {
            "id": run.id, "source_version_id": run.source_version_id, "pipeline_version": run.pipeline_version,
            "status": run.status, "stage": run.stage, "attempt": run.attempt, "error_code": run.error_code,
            "counts": run.counts or {}, "checkpoint": run.checkpoint or {},
            "started_at": run.started_at, "finished_at": run.finished_at,
        }

    def get_ingestion(self, ingestion_id: UUID) -> dict:
        with self.sessions() as session:
            run = session.get(IngestionRunRecord, ingestion_id)
            if run is None:
                raise KeyError("ingestion not found")
            item = self._ingestion_dict(run)
            item["proposals"] = [
                {"id": p.id, "proposal_type": p.proposal_type, "target_id": p.target_id,
                 "payload": p.payload, "status": p.status, "reviewed_at": p.reviewed_at}
                for p in session.scalars(select(IngestionProposalRecord).where(
                    IngestionProposalRecord.ingestion_run_id == ingestion_id
                )).all()
            ]
            return item

    def advance_ingestion(self, ingestion_id: UUID, expected_stage: str | None = None) -> dict:
        with self.sessions.begin() as session:
            run = session.get(IngestionRunRecord, ingestion_id)
            if run is None:
                raise KeyError("ingestion not found")
            if expected_stage is not None and run.stage != expected_stage:
                raise ValueError("ingestion stage changed; reload before advancing")
            if run.status in {"completed", "cancelled", "failed", "needs_manual_input"}:
                return self._ingestion_dict(run)
            version = session.get(SourceVersionRecord, run.source_version_id)
            if version is None or version.content is None:
                run.status, run.stage, run.error_code = "needs_manual_input", "extract", "source_content_unavailable"
                run.checkpoint = {"stage": run.stage}
            elif run.stage in {"registered", "extract"}:
                run.status, run.stage = "running", "extracted"
                run.started_at = run.started_at or self.now()
                run.counts = {**(run.counts or {}), "source_bytes": len(version.content.encode("utf-8"))}
                run.checkpoint = {"stage": run.stage, "content_sha256": version.content_sha256}
            elif run.stage == "extracted":
                evidence_count = len(session.scalars(select(EvidenceRecord).where(
                    EvidenceRecord.source_version_id == version.id
                )).all())
                run.stage = "evidence_ready"
                run.counts = {**(run.counts or {}), "evidence": evidence_count}
                run.checkpoint = {"stage": run.stage}
            elif run.stage == "evidence_ready":
                proposal_count = len(session.scalars(select(IngestionProposalRecord).where(
                    IngestionProposalRecord.ingestion_run_id == run.id
                )).all())
                run.status, run.stage = "awaiting_review", "awaiting_review"
                run.counts = {**(run.counts or {}), "proposals": proposal_count}
                run.checkpoint = {"stage": run.stage}
            elif run.stage == "awaiting_review":
                pending = session.scalar(select(IngestionProposalRecord.id).where(
                    IngestionProposalRecord.ingestion_run_id == run.id,
                    IngestionProposalRecord.status == "pending",
                ))
                if pending is None:
                    run.status, run.stage = "completed", "completed"
                    run.finished_at = self.now()
                    run.checkpoint = {"stage": run.stage}
            else:
                raise ValueError("unsupported ingestion stage")
            session.add(AuditEventRecord(
                id=uuid4(), action="ingestion.advanced", resource_type="ingestion_run", resource_id=run.id,
                reason=f"pipeline advanced to {run.stage}", audit_metadata={"stage": run.stage, "status": run.status},
            ))
            session.flush()
            return self._ingestion_dict(run)

    def cancel_ingestion(self, ingestion_id: UUID, reason: str) -> dict:
        with self.sessions.begin() as session:
            run = session.get(IngestionRunRecord, ingestion_id)
            if run is None:
                raise KeyError("ingestion not found")
            if run.status == "completed":
                raise ValueError("completed ingestion cannot be cancelled")
            run.status, run.stage, run.error_code = "cancelled", "cancelled", "cancelled_by_user"
            run.finished_at = self.now()
            session.add(AuditEventRecord(
                id=uuid4(), action="ingestion.cancelled", resource_type="ingestion_run", resource_id=run.id,
                reason=reason,
            ))
            session.flush()
            return self._ingestion_dict(run)

    def add_evidence(self, source_version_id: UUID, quote: str, start: int, end: int) -> dict:
        with self.sessions.begin() as session:
            version = session.get(SourceVersionRecord, source_version_id)
            if version is None or version.content is None:
                raise KeyError("source version not found")
            candidate = EvidenceCandidate(source_version_id, quote, start, end)
            validate_evidence(version.content, candidate)
            item = {"id": candidate.id, "source_version_id": source_version_id, "quote": quote,
                    "start_offset": start, "end_offset": end, "quote_sha256": candidate.quote_sha256,
                    "verification_status": "verified", "created_at": self.now()}
            session.add(EvidenceRecord(id=candidate.id, source_version_id=source_version_id, quote=quote,
                                       locator={"start": start, "end": end}, quote_sha256=candidate.quote_sha256,
                                       verification_status="verified"))
            session.add(AuditEventRecord(id=uuid4(), action="evidence.created", resource_type="evidence",
                                         resource_id=candidate.id, reason="quote validated against source"))
        return item

    def add_entity(self, entity_type: str, name: str) -> Entity:
        entity = Entity(name, EntityType(entity_type), uuid4())
        with self.sessions.begin() as session:
            session.add(EntityRecord(id=entity.id, entity_type=entity.entity_type.value,
                                     canonical_name=entity.canonical_name))
            session.add(AuditEventRecord(id=uuid4(), action="entity.created", resource_type="entity",
                                         resource_id=entity.id, reason="manual entity creation"))
        return entity

    def get_or_create_entity(self, entity_type: str, name: str) -> tuple[Entity, bool]:
        """Return an entity keyed by its case-insensitive canonical name.

        This is intentionally an application-level upsert because the existing
        database schema predates a unique canonical-name constraint. The type
        is checked on an existing record to prevent a seed or import from
        silently reusing a name for a different kind of entity.
        """
        requested_type = EntityType(entity_type)
        canonical_name = name.strip()
        if not canonical_name:
            raise ValueError("canonical_name must not be empty")
        with self.sessions.begin() as session:
            record = session.scalar(
                select(EntityRecord).where(func.lower(EntityRecord.canonical_name) == canonical_name.lower())
            )
            if record is not None:
                if record.entity_type != requested_type.value:
                    raise ValueError(
                        f"canonical_name already exists with entity_type={record.entity_type}"
                    )
                return Entity(record.canonical_name, EntityType(record.entity_type), record.id), False

            entity = Entity(canonical_name, requested_type, uuid4())
            session.add(EntityRecord(id=entity.id, entity_type=entity.entity_type.value,
                                     canonical_name=entity.canonical_name))
            session.add(AuditEventRecord(id=uuid4(), action="entity.created", resource_type="entity",
                                         resource_id=entity.id, reason="idempotent seed or import"))
            return entity, True

    def add_assertion_if_missing(self, data: dict) -> tuple[dict, bool]:
        """Create a relationship once, keyed by subject/object/type."""
        with self.sessions.begin() as session:
            subject = session.get(EntityRecord, data["subject_id"])
            object_ = session.get(EntityRecord, data["object_id"])
            if subject is None or object_ is None:
                raise KeyError("entity not found")
            existing = session.scalar(
                select(AssertionRecord).where(
                    AssertionRecord.subject_id == data["subject_id"],
                    AssertionRecord.object_id == data["object_id"],
                    AssertionRecord.relation_type == data["relation_type"],
                )
            )
            if existing is not None:
                return {
                    "id": existing.id,
                    "subject_id": existing.subject_id,
                    "object_id": existing.object_id,
                    "relation_type": existing.relation_type,
                    "status": existing.status,
                }, False

            assertion = RelationshipAssertion(
                data["subject_id"], data["object_id"], data["relation_type"], AssertionOrigin.DOCUMENTARY,
                confidence=data.get("confidence"),
            )
            session.add(AssertionRecord(
                id=assertion.id, subject_id=assertion.subject_id, object_id=assertion.object_id,
                relation_type=assertion.relation_type, origin=assertion.origin.value,
                status=assertion.status.value, confidence=assertion.confidence,
            ))
            session.add(AuditEventRecord(id=uuid4(), action="assertion.proposed", resource_type="assertion",
                                         resource_id=assertion.id, reason="idempotent synthetic seed"))
            session.add(OutboxEventRecord(id=uuid4(), event_type="assertion.proposed.v1",
                                          aggregate_id=assertion.id,
                                          payload={"assertion_id": str(assertion.id), "status": "proposed"}))
            return {
                "id": assertion.id,
                "subject_id": assertion.subject_id,
                "object_id": assertion.object_id,
                "relation_type": assertion.relation_type,
                "status": assertion.status.value,
            }, True

    def list_entities(self) -> list[dict]:
        with self.sessions() as session:
            return [_entity_dict(record) for record in session.scalars(select(EntityRecord)).all()]

    def get_entity_profile(self, entity_id: UUID) -> dict:
        with self.sessions() as session:
            entity = session.get(EntityRecord, entity_id)
            if entity is None:
                raise KeyError("entity not found")
            profile = session.get(EntityProfileRecord, entity_id)
            return self._profile_dict(entity, profile)

    def update_entity_profile(self, entity_id: UUID, data: dict) -> dict:
        with self.sessions.begin() as session:
            entity = session.get(EntityRecord, entity_id)
            if entity is None:
                raise KeyError("entity not found")
            profile = session.get(EntityProfileRecord, entity_id)
            if profile is None:
                profile = EntityProfileRecord(entity_id=entity_id, tags=[])
                session.add(profile)
            structured = data.pop("structured_data", None)
            if structured is not None:
                cleaned = {}
                for field, item in structured.items():
                    if field not in PROFILE_FIELDS:
                        raise ValueError(f"unsupported structured profile field: {field}")
                    entry = dict(item)
                    sensitivity = entry.get("sensitivity") or default_sensitivity(field)
                    if default_sensitivity(field) == "restricted" and sensitivity != "restricted":
                        raise ValueError(f"field {field} must remain restricted")
                    entry["sensitivity"] = sensitivity
                    cleaned[field] = entry
                profile.structured_data = {**(profile.structured_data or {}), **cleaned}
            for field, value in data.items():
                setattr(profile, field, value)
            session.flush()
            session.add(AuditEventRecord(id=uuid4(), action="entity_profile.updated", resource_type="entity",
                                         resource_id=entity_id, reason="profile edited by authenticated actor",
                                         audit_metadata={"changed_fields": list(data) + list(structured or {}),
                                                         "contains_restricted": any(default_sensitivity(field) == "restricted" for field in (structured or {}))}))
            return self._profile_dict(entity, profile)

    @staticmethod
    def _profile_dict(entity: EntityRecord, profile: EntityProfileRecord | None) -> dict:
        return {
            "entity_id": entity.id,
            "entity_type": entity.entity_type,
            "canonical_name": entity.canonical_name,
            "headline": profile.headline if profile else None,
            "bio": profile.bio if profile else None,
            "location": profile.location if profile else None,
            "organization": profile.organization if profile else None,
            "role": profile.role if profile else None,
            "tags": profile.tags if profile else [],
            "extended_data": profile.extended_data if profile else {},
            "confidence": profile.confidence if profile else None,
            "status": profile.status if profile else "proposed",
            "structured_data": profile.structured_data if profile else {},
            "created_at": profile.created_at if profile else None,
            "updated_at": profile.updated_at if profile else None,
        }

    def list_entity_comments(self, entity_id: UUID) -> list[dict]:
        with self.sessions() as session:
            if session.get(EntityRecord, entity_id) is None:
                raise KeyError("entity not found")
            records = session.scalars(
                select(EntityCommentRecord).where(EntityCommentRecord.entity_id == entity_id)
                .order_by(EntityCommentRecord.comment_id, EntityCommentRecord.version)
            ).all()
            return [self._comment_dict(record) for record in records]

    def add_entity_comment(self, entity_id: UUID, data: dict) -> dict:
        with self.sessions.begin() as session:
            if session.get(EntityRecord, entity_id) is None:
                raise KeyError("entity not found")
            comment_id = data.get("comment_id") or uuid4()
            latest = session.scalar(
                select(EntityCommentRecord).where(
                    EntityCommentRecord.entity_id == entity_id,
                    EntityCommentRecord.comment_id == comment_id,
                ).order_by(EntityCommentRecord.version.desc())
            )
            version = latest.version + 1 if latest else 1
            if latest:
                latest.status = "archived"
            record = EntityCommentRecord(
                id=uuid4(), comment_id=comment_id, entity_id=entity_id, version=version,
                previous_version_id=latest.id if latest else None, author_type=data["author_type"],
                author_id=data.get("author_id"), body=data["body"], visibility=data["visibility"],
                status=data["status"],
            )
            session.add(record)
            session.add(AuditEventRecord(id=uuid4(), action="entity_comment.created", resource_type="entity",
                                         resource_id=entity_id, reason=f"comment version {version} created"))
            session.flush()
            return self._comment_dict(record)

    @staticmethod
    def _comment_dict(record: EntityCommentRecord) -> dict:
        return {"id": record.id, "comment_id": record.comment_id, "entity_id": record.entity_id,
                "version": record.version, "previous_version_id": record.previous_version_id,
                "author_type": record.author_type, "author_id": record.author_id, "body": record.body,
                "visibility": record.visibility, "status": record.status,
                "created_at": record.created_at, "updated_at": record.updated_at}

    def add_assertion(self, data: dict) -> dict:
        with self.sessions.begin() as session:
            if session.get(EntityRecord, data["subject_id"]) is None or session.get(EntityRecord, data["object_id"]) is None:
                raise KeyError("entity not found")
            evidence_ids = data.get("evidence_ids", [])
            evidence_records = [session.get(EvidenceRecord, evidence_id) for evidence_id in evidence_ids]
            if any(record is None for record in evidence_records):
                raise KeyError("evidence not found")
            ingestion_run_id = data.get("ingestion_run_id")
            if ingestion_run_id is not None and session.get(IngestionRunRecord, ingestion_run_id) is None:
                raise KeyError("ingestion not found")
            assertion = RelationshipAssertion(data["subject_id"], data["object_id"], data["relation_type"],
                                              AssertionOrigin.DOCUMENTARY, valid_from=data.get("valid_from"),
                                              valid_to=data.get("valid_to"))
            session.add(AssertionRecord(id=assertion.id, subject_id=assertion.subject_id, object_id=assertion.object_id,
                                        relation_type=assertion.relation_type, origin=assertion.origin.value,
                                        status="proposed", publication_status="pending_review",
                                        valid_from=assertion.valid_from, valid_to=assertion.valid_to,
                                        confidence=data.get("confidence"), revision=1))
            session.add(AuditEventRecord(id=uuid4(), action="assertion.proposed", resource_type="assertion",
                                         resource_id=assertion.id, reason="proposal created with linked evidence"))
            for evidence_id in evidence_ids:
                session.add(AssertionEvidenceRecord(assertion_id=assertion.id, evidence_id=evidence_id))
                evidence = session.get(EvidenceRecord, evidence_id)
                session.add(AssertionProvenanceRecord(
                    id=uuid4(), assertion_id=assertion.id, source_version_id=evidence.source_version_id,
                    evidence_id=evidence_id, extraction_run_id=ingestion_run_id, stance="supports",
                ))
            if ingestion_run_id is not None:
                session.add(IngestionProposalRecord(
                    id=uuid4(), ingestion_run_id=ingestion_run_id, proposal_type="assertion",
                    target_id=assertion.id, payload={"assertion_id": str(assertion.id)}, status="pending",
                ))
            session.add(OutboxEventRecord(id=uuid4(), event_type="assertion.proposed.v1", aggregate_id=assertion.id,
                                          payload={"assertion_id": str(assertion.id), "status": "proposed"}))
            return {"id": assertion.id, **data, "status": "proposed", "publication_status": "pending_review",
                    "created_at": self.now()}

    def list_assertions(self) -> list[dict]:
        with self.sessions() as session:
            assertions = session.scalars(select(AssertionRecord)).all()
            result = []
            for r in assertions:
                provenance = session.scalars(select(AssertionProvenanceRecord).where(
                    AssertionProvenanceRecord.assertion_id == r.id
                )).all()
                result.append({"id": r.id, "subject_id": r.subject_id, "object_id": r.object_id,
                               "relation_type": r.relation_type, "origin": r.origin, "status": r.status,
                               "publication_status": r.publication_status, "confidence": r.confidence,
                               "valid_from": r.valid_from, "valid_to": r.valid_to, "recorded_at": r.recorded_at,
                               "revision": r.revision, "provenance": [
                                   {"source_version_id": p.source_version_id, "evidence_id": p.evidence_id,
                                    "extraction_run_id": p.extraction_run_id, "stance": p.stance,
                                    "observed_at": p.observed_at}
                                   for p in provenance
                               ]})
            return result

    def list_reviews(self) -> list[dict]:
        return [item for item in self.list_assertions() if item["status"] == "proposed"]

    def review_assertion(self, assertion_id: UUID, action: str, reason: str, expected_status: str) -> dict:
        with self.sessions.begin() as session:
            record = session.get(AssertionRecord, assertion_id)
            if record is None:
                raise KeyError("assertion not found")
            if record.status != expected_status:
                raise ValueError("assertion status changed; reload before reviewing")
            provenance = session.scalars(select(AssertionProvenanceRecord).where(
                AssertionProvenanceRecord.assertion_id == assertion_id
            )).all()
            for item in provenance:
                source_version = session.get(SourceVersionRecord, item.source_version_id)
                if source_version is not None:
                    self._require_source_permission(session, source_version.source_id, "review")
                    if action == "approve":
                        self._require_source_permission(session, source_version.source_id, "publish")
            record.status = "user_confirmed" if action == "approve" else "rejected"
            record.publication_status = "published" if action == "approve" else "withdrawn"
            record.revision += 1
            session.add(AuditEventRecord(id=uuid4(), action=f"assertion.{action}", resource_type="assertion",
                                         resource_id=assertion_id, reason=reason))
            session.add(ReviewDecisionRecord(
                id=uuid4(), target_id=assertion_id, target_type="assertion", action=action, reason=reason,
                actor_id="owner", expected_version=record.revision - 1,
            ))
            proposal = session.scalar(select(IngestionProposalRecord).where(
                IngestionProposalRecord.target_id == assertion_id,
                IngestionProposalRecord.proposal_type == "assertion",
                IngestionProposalRecord.status == "pending",
            ))
            if proposal is not None:
                proposal.status = "approved" if action == "approve" else "rejected"
                proposal.reviewed_at = self.now()
            session.add(OutboxEventRecord(id=uuid4(), event_type="assertion.reviewed.v1", aggregate_id=assertion_id,
                                          payload={"assertion_id": str(assertion_id), "status": record.status}))
            return {"id": record.id, "status": record.status,
                    "publication_status": "published" if action == "approve" else "withdrawn",
                    "review_reason": reason}


store = Store()
