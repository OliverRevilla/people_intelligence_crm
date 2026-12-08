from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from people_crm.domain.research import ResearchJob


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


class ProviderCredentialsUpdate(BaseModel):
    credentials: dict[str, str] = Field(min_length=1)

    @field_validator("credentials")
    @classmethod
    def credentials_must_not_be_empty(cls, value: dict[str, str]) -> dict[str, str]:
        if any(not name.strip() or not secret.strip() for name, secret in value.items()):
            raise ValueError("Credential names and values cannot be empty")
        return value


class ResearchLimitsInput(BaseModel):
    max_time_seconds: float = Field(default=30.0, gt=0, le=3600)
    max_tokens: int = Field(default=2_000, gt=0, le=1_000_000)
    max_calls: int = Field(default=10, gt=0, le=10_000)


class ResearchCreate(BaseModel):
    query: str = Field(min_length=1, max_length=2_000)
    limits: ResearchLimitsInput = Field(default_factory=ResearchLimitsInput)


class ResearchResume(BaseModel):
    limits: ResearchLimitsInput | None = None


class ResearchJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    query: str
    limits: ResearchLimitsInput
    status: str
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    calls_used: int
    tokens_used: int
    result: dict | None
    error: str | None

    @classmethod
    def from_job(cls, job: ResearchJob) -> "ResearchJobResponse":
        return cls.model_validate(job.to_dict())


class Resource(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
