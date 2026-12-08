from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SourceCreate(BaseModel):
    kind: str = Field(pattern="^(manual_text|file|url_reference)$")
    title: str = Field(min_length=1, max_length=500)
    original_url: HttpUrl | None = None
    permission_basis: str = Field(min_length=1, max_length=200)


class SourceVersionCreate(BaseModel):
    media_type: str = Field(pattern="^(text/plain|application/pdf)$")
    content: str = Field(min_length=1)


class EvidenceCreate(BaseModel):
    source_version_id: UUID
    quote: str = Field(min_length=1)
    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)


class EntityCreate(BaseModel):
    entity_type: str
    canonical_name: str = Field(min_length=1, max_length=500)


class AssertionCreate(BaseModel):
    subject_id: UUID
    object_id: UUID
    relation_type: str = Field(min_length=1, max_length=80)
    evidence_ids: list[UUID] = Field(default_factory=list)
    valid_from: date | None = None
    valid_to: date | None = None


class ReviewCreate(BaseModel):
    action: str = Field(pattern="^(approve|reject)$")
    reason: str = Field(min_length=1, max_length=1000)
    expected_status: str = "proposed"


class Resource(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
