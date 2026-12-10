from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from people_crm.domain.profile_fields import PROFILE_FIELDS
from people_crm.domain.research import ResearchJob


class SourceCreate(BaseModel):
    kind: str = Field(pattern="^(manual_text|file|url_reference)$")
    title: str = Field(min_length=1, max_length=500)
    original_url: HttpUrl | None = None
    permission_basis: str = Field(min_length=1, max_length=200)
    allowed_actions: list[str] = Field(
        default_factory=lambda: ["capture", "ingest", "review", "publish"], max_length=8
    )
    permission_expires_at: datetime | None = None

    @field_validator("allowed_actions")
    @classmethod
    def validate_allowed_actions(cls, value: list[str]) -> list[str]:
        allowed = {"capture", "ingest", "review", "publish"}
        if not value or any(action not in allowed for action in value) or len(set(value)) != len(value):
            raise ValueError("allowed_actions must contain unique actions from the source permission catalog")
        return value


class SourcePermissionPatch(BaseModel):
    allowed_actions: list[str] = Field(max_length=8)
    permission_expires_at: datetime | None = None

    @field_validator("allowed_actions")
    @classmethod
    def validate_allowed_actions(cls, value: list[str]) -> list[str]:
        allowed = {"capture", "ingest", "review", "publish"}
        if not value or any(action not in allowed for action in value) or len(set(value)) != len(value):
            raise ValueError("allowed_actions must contain unique actions from the source permission catalog")
        return value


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


class EntityProfilePatch(BaseModel):
    headline: str | None = Field(default=None, max_length=500)
    bio: str | None = Field(default=None, max_length=20_000)
    location: str | None = Field(default=None, max_length=300)
    organization: str | None = Field(default=None, max_length=500)
    role: str | None = Field(default=None, max_length=300)
    tags: list[str] | None = Field(default=None, max_length=50)
    extended_data: dict | None = Field(default=None)
    confidence: float | None = Field(default=None, ge=0, le=1)
    status: str | None = Field(default=None, pattern="^(proposed|corroborated|user_confirmed|rejected|archived)$")
    structured_data: dict[str, "ProfileFieldInput"] | None = None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        cleaned = [tag.strip() for tag in value]
        if any(not tag or len(tag) > 100 for tag in cleaned) or len(set(cleaned)) != len(cleaned):
            raise ValueError("tags must contain unique, non-empty values of at most 100 characters")
        return cleaned

    @model_validator(mode="after")
    def require_a_field(self) -> "EntityProfilePatch":
        if not self.model_fields_set:
            raise ValueError("at least one profile field is required")
        if self.structured_data is not None:
            unknown = set(self.structured_data) - PROFILE_FIELDS
            if unknown:
                raise ValueError(f"unsupported structured profile fields: {sorted(unknown)}")
        return self


class ProfileFieldInput(BaseModel):
    value: object
    sensitivity: str | None = Field(default=None, pattern="^(public|internal|restricted)$")
    source: str | None = Field(default=None, max_length=500)
    evidence_ids: list[UUID] = Field(default_factory=list, max_length=50)
    confidence: float | None = Field(default=None, ge=0, le=1)
    observed_at: datetime | None = None

    @field_validator("source")
    @classmethod
    def clean_source(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class EntityCommentCreate(BaseModel):
    comment_id: UUID | None = None
    author_type: str = Field(pattern="^(owner|agent)$")
    author_id: str | None = Field(default=None, max_length=200)
    body: str = Field(min_length=1, max_length=20_000)
    visibility: str = Field(default="private", pattern="^(private|team|public)$")
    status: str = Field(default="active", pattern="^(active|archived)$")

    @field_validator("body")
    @classmethod
    def body_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("body must not be blank")
        return value


class AssertionCreate(BaseModel):
    subject_id: UUID
    object_id: UUID
    relation_type: str = Field(min_length=1, max_length=80)
    evidence_ids: list[UUID] = Field(default_factory=list)
    valid_from: date | None = None
    valid_to: date | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    ingestion_run_id: UUID | None = None


class ReviewCreate(BaseModel):
    action: str = Field(pattern="^(approve|reject)$")
    reason: str = Field(min_length=1, max_length=1000)
    expected_status: str = "proposed"


class IngestionCreate(BaseModel):
    source_version_id: UUID
    pipeline_version: str = Field(default="stage3-v1", min_length=1, max_length=80)


class IngestionAdvance(BaseModel):
    expected_stage: str | None = Field(default=None, max_length=80)


class IngestionCancel(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)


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
