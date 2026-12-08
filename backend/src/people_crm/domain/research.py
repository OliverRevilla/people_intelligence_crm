from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4


class ResearchStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED_BUDGET = "paused_budget"
    CANCEL_REQUESTED = "cancel_requested"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class ResearchLimits:
    max_time_seconds: float = 30.0
    max_tokens: int = 2_000
    max_calls: int = 10


@dataclass(frozen=True)
class ResearchRequest:
    query: str
    limits: ResearchLimits = field(default_factory=ResearchLimits)


@dataclass
class ResearchJob:
    id: UUID
    query: str
    limits: ResearchLimits
    status: ResearchStatus = ResearchStatus.QUEUED
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    started_at: datetime | None = None
    finished_at: datetime | None = None
    calls_used: int = 0
    tokens_used: int = 0
    result: dict[str, Any] | None = None
    error: str | None = None

    @classmethod
    def create(cls, request: ResearchRequest) -> ResearchJob:
        return cls(id=uuid4(), query=request.query, limits=request.limits)

    def touch(self) -> None:
        self.updated_at = datetime.now(UTC)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": str(self.id),
            "query": self.query,
            "limits": {
                "max_time_seconds": self.limits.max_time_seconds,
                "max_tokens": self.limits.max_tokens,
                "max_calls": self.limits.max_calls,
            },
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "calls_used": self.calls_used,
            "tokens_used": self.tokens_used,
            "result": self.result,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ResearchJob:
        parse = lambda value: datetime.fromisoformat(value) if value else None
        job = cls(
            id=UUID(data["id"]),
            query=data["query"],
            limits=ResearchLimits(**data["limits"]),
            status=ResearchStatus(data["status"]),
            created_at=parse(data["created_at"]),
            updated_at=parse(data["updated_at"]),
            started_at=parse(data.get("started_at")),
            finished_at=parse(data.get("finished_at")),
            calls_used=data.get("calls_used", 0),
            tokens_used=data.get("tokens_used", 0),
            result=data.get("result"),
            error=data.get("error"),
        )
        if job.status in {ResearchStatus.RUNNING, ResearchStatus.CANCEL_REQUESTED}:
            job.status = ResearchStatus.QUEUED
            job.error = "Recovered after process restart"
            job.touch()
        return job
