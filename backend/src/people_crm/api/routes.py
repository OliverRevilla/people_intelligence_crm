from fastapi import APIRouter, HTTPException, status

from people_crm.api.schemas import (
    AssertionCreate,
    EntityCreate,
    EvidenceCreate,
    ReviewCreate,
    SourceCreate,
    SourceVersionCreate,
)
from people_crm.api.store import store

router = APIRouter(prefix="/api/v1")


@router.post("/sources", status_code=status.HTTP_201_CREATED)
def create_source(payload: SourceCreate):
    return store.add_source(payload.model_dump(mode="json"))


@router.get("/sources")
def list_sources():
    return list(store.sources.values())


@router.post("/sources/{source_id}/versions", status_code=status.HTTP_201_CREATED)
def create_version(source_id: str, payload: SourceVersionCreate):
    try:
        from uuid import UUID
        return store.add_version(UUID(source_id), payload.media_type, payload.content)
    except (KeyError, ValueError) as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/evidence", status_code=status.HTTP_201_CREATED)
def create_evidence(payload: EvidenceCreate):
    try:
        return store.add_evidence(payload.source_version_id, payload.quote, payload.start_offset, payload.end_offset)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/entities", status_code=status.HTTP_201_CREATED)
def create_entity(payload: EntityCreate):
    try:
        entity = store.add_entity(payload.entity_type, payload.canonical_name)
        return {"id": entity.id, "entity_type": entity.entity_type, "canonical_name": entity.canonical_name}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/entities")
def list_entities():
    return [{"id": e.id, "entity_type": e.entity_type, "canonical_name": e.canonical_name} for e in store.entities.values()]


@router.post("/assertions", status_code=status.HTTP_201_CREATED)
def create_assertion(payload: AssertionCreate):
    try:
        return store.add_assertion(payload.model_dump())
    except (KeyError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/assertions")
def list_assertions():
    return list(store.assertions.values())


@router.post("/assertions/{assertion_id}/review")
def review_assertion(assertion_id: str, payload: ReviewCreate):
    from uuid import UUID
    item = store.assertions.get(UUID(assertion_id))
    if item is None:
        raise HTTPException(404, "assertion not found")
    item["status"] = "user_confirmed" if payload.action == "approve" else "rejected"
    item["publication_status"] = "published" if payload.action == "approve" else "withdrawn"
    item["review_reason"] = payload.reason
    return item
