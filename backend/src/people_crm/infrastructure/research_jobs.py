from __future__ import annotations

import json
import os
from pathlib import Path
from threading import RLock
from uuid import UUID

from people_crm.domain.research import ResearchJob


class LocalResearchJobRepository:
    """Small local repository; writes are atomic and safe for one API process."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = RLock()
        self._jobs: dict[UUID, ResearchJob] = {}
        self._load()

    def _load(self) -> None:
        with self._lock:
            if not self.path.exists():
                return
            try:
                payload = json.loads(self.path.read_text(encoding="utf-8"))
                self._jobs = {
                    job.id: job for job in (ResearchJob.from_dict(item) for item in payload)
                }
            except (OSError, ValueError, TypeError, KeyError):
                # A corrupt local cache must not prevent the API from starting.
                self._jobs = {}

    def _flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps([job.to_dict() for job in self._jobs.values()], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary, self.path)

    def save(self, job: ResearchJob) -> ResearchJob:
        with self._lock:
            self._jobs[job.id] = job
            self._flush()
        return job

    def get(self, job_id: UUID) -> ResearchJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self) -> list[ResearchJob]:
        with self._lock:
            return list(self._jobs.values())
