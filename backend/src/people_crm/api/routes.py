from fastapi import APIRouter, Depends, HTTPException, status

from people_crm.api.schemas import (
    AssertionCreate,
    EntityCreate,
    EvidenceCreate,
    ReviewCreate,
    SourceCreate,
    SourceVersionCreate,
)
from people_crm.api.store import store
from people_crm.identity_access.auth import get_current_actor, require_csrf

router = APIRouter(prefix="/api/v1")


@router.post("/sources", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_source(payload: SourceCreate):
    return store.add_source(payload.model_dump(mode="json"))


@router.get("/sources", dependencies=[Depends(get_current_actor)])
def list_sources():
    return store.list_sources()


@router.post("/sources/{source_id}/versions", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_version(source_id: str, payload: SourceVersionCreate):
    try:
        from uuid import UUID
        return store.add_version(UUID(source_id), payload.media_type, payload.content)
    except (KeyError, ValueError) as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/evidence", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_evidence(payload: EvidenceCreate):
    try:
        return store.add_evidence(payload.source_version_id, payload.quote, payload.start_offset, payload.end_offset)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/entities", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_entity(payload: EntityCreate):
    try:
        entity = store.add_entity(payload.entity_type, payload.canonical_name)
        return {"id": entity.id, "entity_type": entity.entity_type, "canonical_name": entity.canonical_name}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/entities", dependencies=[Depends(get_current_actor)])
def list_entities():
    return store.list_entities()


@router.post("/assertions", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_assertion(payload: AssertionCreate):
    try:
        return store.add_assertion(payload.model_dump())
    except (KeyError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/assertions", dependencies=[Depends(get_current_actor)])
def list_assertions():
    return store.list_assertions()


@router.post("/assertions/{assertion_id}/review", dependencies=[Depends(require_csrf)])
def review_assertion(assertion_id: str, payload: ReviewCreate):
    from uuid import UUID
    try:
        return store.review_assertion(UUID(assertion_id), payload.action, payload.reason, payload.expected_status)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
