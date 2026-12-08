from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from people_crm.domain.research import (
    ResearchJob,
    ResearchLimits,
    ResearchRequest,
    ResearchStatus,
)
from people_crm.infrastructure.research_jobs import LocalResearchJobRepository


class ResearchCancelled(Exception):
    pass


class ResearchBudgetExceeded(Exception):
    pass


@dataclass
class ExecutionControl:
    limits: ResearchLimits
    started_monotonic: float
    cancel_event: asyncio.Event
    calls_used: int = 0
    tokens_used: int = 0

    def checkpoint(self, tokens: int = 0) -> None:
        if self.cancel_event.is_set():
            raise ResearchCancelled
        if time.monotonic() - self.started_monotonic >= self.limits.max_time_seconds:
            raise ResearchBudgetExceeded("time limit reached")
        if self.calls_used >= self.limits.max_calls:
            raise ResearchBudgetExceeded("call limit reached")
        if self.tokens_used + tokens > self.limits.max_tokens:
            raise ResearchBudgetExceeded("token limit reached")


class ResearchModelAdapter(Protocol):
    async def execute(self, query: str, control: ExecutionControl) -> dict:
        """Execute one investigation through a provider-independent contract."""


class SimulatedResearchModel:
    def __init__(self, steps: int = 3, delay_seconds: float = 0.01):
        self.steps = steps
        self.delay_seconds = delay_seconds

    async def execute(self, query: str, control: ExecutionControl) -> dict:
        findings: list[dict[str, str]] = []
        for index in range(self.steps):
            control.checkpoint(tokens=40)
            await asyncio.sleep(self.delay_seconds)
            control.calls_used += 1
            control.tokens_used += 40
            findings.append({"source": "simulated", "text": f"Finding {index + 1} for: {query}"})
        return {"summary": f"Simulated investigation for: {query}", "findings": findings}


class ResearchService:
    def __init__(self, repository: LocalResearchJobRepository, adapter: ResearchModelAdapter):
        self.repository = repository
        self.adapter = adapter
        self._tasks: dict[UUID, asyncio.Task[None]] = {}
        self._cancel_events: dict[UUID, asyncio.Event] = {}

    def create(self, request: ResearchRequest) -> ResearchJob:
        job = ResearchJob.create(request)
        self.repository.save(job)
        return job

    def start(self, job: ResearchJob) -> None:
        if job.id not in self._tasks or self._tasks[job.id].done():
            self._tasks[job.id] = asyncio.create_task(self._run(job.id))

    async def _run(self, job_id: UUID) -> None:
        job = self.repository.get(job_id)
        if job is None or job.status not in {ResearchStatus.QUEUED, ResearchStatus.CANCEL_REQUESTED}:
            return
        event = self._cancel_events.setdefault(job_id, asyncio.Event())
        if job.status == ResearchStatus.CANCEL_REQUESTED:
            job.status = ResearchStatus.CANCELLED
            job.finished_at = datetime.now(UTC)
            job.touch()
            self.repository.save(job)
            return
        job.status = ResearchStatus.RUNNING
        job.started_at = datetime.now(UTC)
        job.touch()
        self.repository.save(job)
        control = ExecutionControl(job.limits, time.monotonic(), event, job.calls_used, job.tokens_used)
        try:
            job.result = await self.adapter.execute(job.query, control)
            job.calls_used, job.tokens_used = control.calls_used, control.tokens_used
            job.status = ResearchStatus.COMPLETED
        except ResearchCancelled:
            job.status = ResearchStatus.CANCELLED
        except ResearchBudgetExceeded as exc:
            job.status = ResearchStatus.PAUSED_BUDGET
            job.error = str(exc)
            job.calls_used, job.tokens_used = control.calls_used, control.tokens_used
        except Exception:  # noqa: BLE001 - adapter failures become a stable job failure
            job.status = ResearchStatus.FAILED
            job.error = "Research adapter failed"
        finally:
            job.finished_at = datetime.now(UTC)
            job.touch()
            self.repository.save(job)

    def get(self, job_id: UUID) -> ResearchJob | None:
        return self.repository.get(job_id)

    def list(self) -> list[ResearchJob]:
        return self.repository.list()

    def request_cancel(self, job_id: UUID) -> ResearchJob:
        job = self._required(job_id)
        if job.status in {ResearchStatus.QUEUED, ResearchStatus.RUNNING}:
            job.status = ResearchStatus.CANCEL_REQUESTED
            job.touch()
            self.repository.save(job)
            self._cancel_events.setdefault(job_id, asyncio.Event()).set()
        return job

    def resume(self, job_id: UUID, limits: ResearchLimits | None = None) -> ResearchJob:
        job = self._required(job_id)
        if job.status not in {ResearchStatus.PAUSED_BUDGET, ResearchStatus.CANCELLED, ResearchStatus.FAILED}:
            raise ValueError("Only paused, cancelled, or failed investigations can be resumed")
        if limits is not None:
            job.limits = limits
        job.calls_used = 0
        job.tokens_used = 0
        job.status = ResearchStatus.QUEUED
        job.error = None
        job.result = None
        job.finished_at = None
        job.touch()
        self._cancel_events[job_id] = asyncio.Event()
        self.repository.save(job)
        self.start(job)
        return job

    def _required(self, job_id: UUID) -> ResearchJob:
        job = self.get(job_id)
        if job is None:
            raise KeyError("Research job not found")
        return job
