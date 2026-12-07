from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from uuid import UUID, uuid4


class EntityType(StrEnum):
    PERSON = "Person"
    ORGANIZATION = "Organization"
    INSTITUTION = "Institution"
    PROJECT = "Project"
    POSITION = "Position"
    EVENT = "Event"
    LOCATION = "Location"
    TOPIC = "Topic"


class AssertionOrigin(StrEnum):
    DOCUMENTARY = "documentary"
    USER_CONFIRMED = "user_confirmed"
    AI_INFERRED = "ai_inferred"


class VerificationStatus(StrEnum):
    PROPOSED = "proposed"
    CORROBORATED = "corroborated"
    USER_CONFIRMED = "user_confirmed"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


@dataclass(frozen=True, slots=True)
class Entity:
    canonical_name: str
    entity_type: EntityType
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not self.canonical_name.strip():
            raise ValueError("canonical_name must not be empty")


@dataclass(frozen=True, slots=True)
class RelationshipAssertion:
    subject_id: UUID
    object_id: UUID
    relation_type: str
    origin: AssertionOrigin
    status: VerificationStatus = VerificationStatus.PROPOSED
    valid_from: date | None = None
    valid_to: date | None = None
    confidence: float | None = None
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if self.subject_id == self.object_id:
            raise ValueError("an assertion cannot relate an entity to itself")
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to must be on or after valid_from")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if not self.relation_type.strip():
            raise ValueError("relation_type must not be empty")
