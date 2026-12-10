"""Deterministic, review-first ingestion pipeline primitives.

Connectors should only provide RawRecord objects. No connector may write directly
to a profile; callers must pass through this pipeline and its source policy.
"""
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from people_crm.domain.ingestion import normalize_name


@dataclass(frozen=True, slots=True)
class RawRecord:
    source_key: str
    external_id: str
    payload: dict[str, Any]
    content: str

    @property
    def content_hash(self) -> str:
        return sha256(self.content.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class Candidate:
    source_key: str
    external_id: str
    fields: dict[str, Any]
    identity_key: str
    content_hash: str
    status: str = "pending_review"


def validate_raw(record: RawRecord) -> None:
    if not record.source_key.strip():
        raise ValueError("source_key must not be empty")
    if not record.external_id.strip():
        raise ValueError("external_id must not be empty")
    if not record.payload:
        raise ValueError("payload must not be empty")


def normalize_record(record: RawRecord) -> Candidate:
    validate_raw(record)
    fields = {str(k).strip(): v for k, v in record.payload.items() if str(k).strip()}
    name = str(fields.get("name") or fields.get("full_name") or "").strip()
    if not name:
        raise ValueError("record requires name or full_name")
    return Candidate(record.source_key, record.external_id, fields, normalize_name(name), record.content_hash)


def resolve_identity(candidate: Candidate, known_names: list[str]) -> str:
    """Return an existing identity key, otherwise the candidate key."""
    if candidate.identity_key in {normalize_name(value) for value in known_names}:
        return candidate.identity_key
    return f"external:{candidate.source_key}:{candidate.external_id}"


def require_source_permission(source_key: str, enabled_sources: set[str]) -> None:
    if source_key not in enabled_sources:
        raise PermissionError(f"source '{source_key}' is not enabled for this investigation")

