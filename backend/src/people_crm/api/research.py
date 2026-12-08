from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from people_crm.api.schemas import ResearchCreate, ResearchJobResponse, ResearchResume
from people_crm.config import settings
from people_crm.domain.research import ResearchLimits, ResearchRequest
from people_crm.identity_access.auth import get_current_actor, require_csrf
from people_crm.infrastructure.research_jobs import LocalResearchJobRepository
from people_crm.services.research import ResearchService, SimulatedResearchModel

router = APIRouter(prefix="/api/v1/researches", tags=["researches"])
_repository = LocalResearchJobRepository(settings.research_jobs_path)
research_service = ResearchService(
    _repository,
    SimulatedResearchModel(settings.research_simulated_steps, settings.research_simulated_delay_seconds),
)


def _limits(payload: ResearchCreate | ResearchResume) -> ResearchLimits | None:
    value = payload.limits
    if value is None:
        return None
    return ResearchLimits(
        max_time_seconds=value.max_time_seconds,
        max_tokens=value.max_tokens,
        max_calls=value.max_calls,
    )


@router.post(
    "",
    response_model=ResearchJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_csrf)],
)
async def create_research(payload: ResearchCreate):
    request = ResearchRequest(payload.query.strip(), _limits(payload))
    job = research_service.create(request)
    research_service.start(job)
    return ResearchJobResponse.from_job(job)


@router.get("", response_model=list[ResearchJobResponse], dependencies=[Depends(get_current_actor)])
def list_researches():
    return [ResearchJobResponse.from_job(job) for job in research_service.list()]


@router.get("/{job_id}", response_model=ResearchJobResponse, dependencies=[Depends(get_current_actor)])
def get_research(job_id: UUID):
    job = research_service.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Research job not found")
    return ResearchJobResponse.from_job(job)


@router.post("/{job_id}/cancel", response_model=ResearchJobResponse, dependencies=[Depends(require_csrf)])
def cancel_research(job_id: UUID):
    try:
        return ResearchJobResponse.from_job(research_service.request_cancel(job_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/{job_id}/resume",
    response_model=ResearchJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_csrf)],
)
async def resume_research(job_id: UUID, payload: ResearchResume | None = None):
    try:
        limits = _limits(payload) if payload is not None else None
        return ResearchJobResponse.from_job(research_service.resume(job_id, limits))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
