from dataclasses import dataclass, field
from hashlib import sha256
from uuid import UUID, uuid4

SUPPORTED_MEDIA_TYPES = {"text/plain", "application/pdf"}


@dataclass(frozen=True, slots=True)
class EvidenceCandidate:
    source_version_id: UUID
    quote: str
    start_offset: int
    end_offset: int
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not self.quote.strip():
            raise ValueError("quote must not be empty")
        if self.start_offset < 0 or self.end_offset <= self.start_offset:
            raise ValueError("evidence offsets must be a non-empty range")

    @property
    def quote_sha256(self) -> str:
        return sha256(self.quote.encode("utf-8")).hexdigest()


def validate_evidence(text: str, candidate: EvidenceCandidate) -> None:
    if candidate.end_offset > len(text):
        raise ValueError("evidence offsets exceed source text")
    if text[candidate.start_offset:candidate.end_offset] != candidate.quote:
        raise ValueError("evidence quote does not match its source text")


def normalize_name(value: str) -> str:
    return " ".join(value.casefold().split())


def identity_match_kind(candidate_name: str, known_names: list[str]) -> str:
    normalized = normalize_name(candidate_name)
    matches = [name for name in known_names if normalize_name(name) == normalized]
    return "possible_match" if matches else "no_match"


def content_sha256(content: str) -> str:
    return sha256(content.encode("utf-8")).hexdigest()
