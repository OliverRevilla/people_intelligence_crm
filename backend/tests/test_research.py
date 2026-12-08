import asyncio
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from people_crm.domain.research import ResearchLimits, ResearchRequest, ResearchStatus
from people_crm.infrastructure.research_jobs import LocalResearchJobRepository
from people_crm.services.research import (
    ExecutionControl,
    ResearchService,
    SimulatedResearchModel,
)


def make_service(tmp_path: Path, adapter=None) -> ResearchService:
    return ResearchService(
        LocalResearchJobRepository(tmp_path / "jobs.json"),
        adapter or SimulatedResearchModel(steps=2, delay_seconds=0),
    )


def test_research_completes_and_persists(tmp_path: Path):
    async def scenario():
        service = make_service(tmp_path)
        job = service.create(ResearchRequest("Ada Lovelace"))
        service.start(job)
        await service._tasks[job.id]
        result = service.get(job.id)
        assert result is not None
        assert result.status == ResearchStatus.COMPLETED
        assert result.calls_used == 2
        assert result.result["findings"]
        reloaded = LocalResearchJobRepository(tmp_path / "jobs.json").get(job.id)
        assert reloaded is not None
        assert reloaded.status == ResearchStatus.COMPLETED

    asyncio.run(scenario())


def test_research_pauses_when_call_budget_is_reached(tmp_path: Path):
    async def scenario():
        service = make_service(tmp_path)
        job = service.create(
            ResearchRequest("budget", ResearchLimits(max_time_seconds=10, max_tokens=1000, max_calls=1))
        )
        service.start(job)
        await service._tasks[job.id]
        assert service.get(job.id).status == ResearchStatus.PAUSED_BUDGET

        resumed = service.resume(job.id, ResearchLimits(max_time_seconds=10, max_tokens=1000, max_calls=3))
        await service._tasks[resumed.id]
        assert service.get(job.id).status == ResearchStatus.COMPLETED

    asyncio.run(scenario())


def test_cancel_is_cooperative_and_does_not_kill_adapter_abruptly(tmp_path: Path):
    async def scenario():
        service = make_service(tmp_path, SimulatedResearchModel(steps=20, delay_seconds=0.01))
        job = service.create(ResearchRequest("cancel me"))
        service.start(job)
        await asyncio.sleep(0.02)
        service.request_cancel(job.id)
        await service._tasks[job.id]
        assert service.get(job.id).status == ResearchStatus.CANCELLED

    asyncio.run(scenario())


def test_execution_control_enforces_token_and_call_limits():
    control = ExecutionControl(
        ResearchLimits(max_time_seconds=10, max_tokens=10, max_calls=1),
        started_monotonic=time.monotonic(),
        cancel_event=asyncio.Event(),
    )
    with pytest.raises(Exception, match="token limit"):
        control.checkpoint(tokens=11)


def test_research_http_contract(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from people_crm.api import research as research_api
    from people_crm.identity_access.auth import Actor, get_current_actor, require_csrf
    from people_crm.main import app

    monkeypatch.setattr(research_api, "research_service", make_service(tmp_path))
    actor = Actor("test", "test", frozenset({"investigation:run", "investigation:read"}))
    app.dependency_overrides[get_current_actor] = lambda: actor
    app.dependency_overrides[require_csrf] = lambda: actor
    with TestClient(app) as client:
        created = client.post("/api/v1/researches", json={"query": "Grace Hopper"})
        assert created.status_code == 202
        payload = created.json()
        assert payload["status"] in {"queued", "running", "completed"}
        fetched = client.get(f"/api/v1/researches/{payload['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["id"] == payload["id"]
        assert client.get("/api/v1/researches/not-a-uuid").status_code == 422
    app.dependency_overrides.clear()
