"""Versioned contract for person profiles and authored comments.

This module deliberately contains no persistence or HTTP handlers.  It defines
the boundary that the future profile API must implement.  In particular,
comment authors are resolved from the authenticated actor; clients may not
choose an arbitrary author.
"""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CommentAuthorRole(StrEnum):
    OWNER = "owner"
    AGENT = "agent"


class ProfileFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=500)
    summary: str | None = Field(default=None, max_length=5_000)
    aliases: list[str] = Field(default_factory=list, max_length=50)
    tags: list[str] = Field(default_factory=list, max_length=50)
    risk_notes: str | None = Field(default=None, max_length=5_000)


class PersonProfileResponse(ProfileFields):
    model_config = ConfigDict(extra="forbid")

    entity_id: UUID
    canonical_name: str
    entity_type: str
    updated_at: datetime | None = None
    version: int = Field(default=0, ge=0)


class PersonProfileUpdate(ProfileFields):
    """Owner-editable fields; identity and audit fields are not client input."""


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=1, max_length=10_000)


class CommentAuthor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    role: CommentAuthorRole


class CommentResponse(CommentCreate):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    entity_id: UUID
    author: CommentAuthor
    created_at: datetime
    updated_at: datetime | None = None


class PersonProfileContract(BaseModel):
    """Complete read model used by the future person detail panel."""

    model_config = ConfigDict(extra="forbid")

    profile: PersonProfileResponse
    comments: list[CommentResponse] = Field(default_factory=list, max_length=500)
