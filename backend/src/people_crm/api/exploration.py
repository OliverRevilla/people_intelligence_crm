"""Local person discovery and reviewable saved searches."""
import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from people_crm.api.store import store
from people_crm.identity_access.auth import get_current_actor, require_csrf
from people_crm.infrastructure.postgres import (
    AssertionRecord,
    EntityProfileRecord,
    EntityRecord,
    SavedSearchRecord,
    SearchCandidateRecord,
)

router = APIRouter(prefix="/api/v1/exploration", tags=["exploration"])
FILTER_FIELDS = {"name", "education", "residence", "work", "role", "source", "status"}


class Filters(BaseModel):
    name: str = Field(default="", max_length=120)
    education: str = Field(default="", max_length=120)
    residence: str = Field(default="", max_length=120)
    work: str = Field(default="", max_length=120)
    role: str = Field(default="", max_length=120)
    source: str = Field(default="", max_length=120)
    status: str = Field(default="", max_length=40)
    min_confidence: float = Field(default=0, ge=0, le=1)
    min_relations: int = Field(default=0, ge=0, le=1000)


class SaveSearch(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    filters: Filters
    allowed_sources: list[str] = Field(default_factory=list, max_length=20)


class Review(BaseModel):
    action: str
    entity_id: UUID | None = None


def _value(data: dict, key: str) -> object:
    return data.get(key, {}).get("value", "")


def _text(value: object) -> str:
    import json
    return json.dumps(value, ensure_ascii=False, default=str).casefold()


def find_people(filters: Filters) -> list[dict]:
    with store.sessions() as session:
        people = session.scalars(select(EntityRecord).where(EntityRecord.entity_type == "Person").order_by(EntityRecord.canonical_name)).all()
        assertions = session.scalars(select(AssertionRecord)).all()
        counts: dict[UUID, int] = {}
        for assertion in assertions:
            counts[assertion.subject_id] = counts.get(assertion.subject_id, 0) + 1
            counts[assertion.object_id] = counts.get(assertion.object_id, 0) + 1
        results = []
        for person in people:
            profile = session.get(EntityProfileRecord, person.id)
            data = profile.structured_data or {} if profile else {}
            fields = {
                "name": person.canonical_name,
                "education": _value(data, "education"),
                "residence": _value(data, "current_address") or (profile.location if profile else ""),
                "work": _value(data, "current_employer") or (profile.organization if profile else ""),
                "role": _value(data, "current_occupation") or (profile.role if profile else ""),
                "source": [item.get("source", "") for item in data.values() if isinstance(item, dict)],
                "status": profile.status if profile else "proposed",
            }
            matched = [key for key in FILTER_FIELDS if getattr(filters, key) and getattr(filters, key).casefold() in _text(fields[key])]
            requested = [key for key in FILTER_FIELDS if getattr(filters, key)]
            if len(matched) != len(requested) or (profile.confidence or 0 if profile else 0) < filters.min_confidence or counts.get(person.id, 0) < filters.min_relations:
                continue
            results.append({"id": person.id, "name": person.canonical_name, "residence": fields["residence"],
                            "work": fields["work"], "role": fields["role"], "education": fields["education"],
                            "status": fields["status"], "confidence": profile.confidence if profile else None,
                            "relations": counts.get(person.id, 0), "sources": sorted(set(fields["source"])),
                            "matched_filters": matched, "updated_at": profile.updated_at if profile else person.created_at})
        return results


@router.post("/people", dependencies=[Depends(get_current_actor)])
def explore_people(filters: Filters):
    return {"results": find_people(filters)}


@router.post("/searches", dependencies=[Depends(require_csrf)])
def save_search(payload: SaveSearch):
    matches = find_people(payload.filters)
    search_id = uuid4()
    with store.sessions.begin() as session:
        session.add(SavedSearchRecord(id=search_id, name=payload.name, filters=payload.filters.model_dump(),
                                      allowed_sources=payload.allowed_sources, created_at=datetime.now(UTC)))
        for match in matches:
            session.add(SearchCandidateRecord(id=uuid4(), search_id=search_id, entity_id=match["id"],
                                               snapshot=json.loads(json.dumps(match, default=str)), status="candidate"))
    return {"id": search_id, "name": payload.name, "result_count": len(matches)}


@router.get("/searches", dependencies=[Depends(get_current_actor)])
def list_searches():
    with store.sessions() as session:
        rows = session.scalars(select(SavedSearchRecord).order_by(SavedSearchRecord.created_at.desc())).all()
        return [{"id": row.id, "name": row.name, "filters": row.filters, "allowed_sources": row.allowed_sources,
                 "created_at": row.created_at} for row in rows]


@router.get("/searches/{search_id}/results", dependencies=[Depends(get_current_actor)])
def search_results(search_id: UUID):
    with store.sessions() as session:
        if session.get(SavedSearchRecord, search_id) is None:
            raise HTTPException(404, "Search not found")
        rows = session.scalars(select(SearchCandidateRecord).where(SearchCandidateRecord.search_id == search_id)).all()
        return [{"id": row.id, "entity_id": row.entity_id, "status": row.status, "snapshot": row.snapshot} for row in rows]


@router.post("/candidates/{candidate_id}/review", dependencies=[Depends(require_csrf)])
def review_candidate(candidate_id: UUID, payload: Review):
    if payload.action not in {"confirmed", "rejected", "attached"}:
        raise HTTPException(422, "Invalid action")
    with store.sessions.begin() as session:
        candidate = session.get(SearchCandidateRecord, candidate_id)
        if candidate is None:
            raise HTTPException(404, "Candidate not found")
        if candidate.status != "candidate":
            raise HTTPException(409, "Candidate already reviewed")
        if payload.action == "attached":
            if payload.entity_id is None or session.get(EntityRecord, payload.entity_id) is None:
                raise HTTPException(422, "Existing entity required")
            candidate.entity_id = payload.entity_id
        candidate.status = payload.action
        candidate.reviewed_at = datetime.now(UTC)
        return {"id": candidate.id, "status": candidate.status, "entity_id": candidate.entity_id}
