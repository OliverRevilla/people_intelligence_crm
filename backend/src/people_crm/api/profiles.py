from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from people_crm.api.schemas import EntityCommentCreate, EntityProfilePatch
from people_crm.api.store import store
from people_crm.identity_access.auth import get_current_actor, require_csrf

router = APIRouter(prefix="/api/v1/entities", tags=["entity profiles"])


def _entity_id(raw: str) -> UUID:
    try:
        return UUID(raw)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid entity id") from exc


@router.get("/{entity_id}/profile", dependencies=[Depends(get_current_actor)])
def get_profile(entity_id: str):
    try:
        return store.get_entity_profile(_entity_id(entity_id))
    except (KeyError, ValueError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.patch("/{entity_id}/profile", dependencies=[Depends(require_csrf)])
def patch_profile(entity_id: str, payload: EntityProfilePatch):
    try:
        return store.update_entity_profile(_entity_id(entity_id), payload.model_dump(exclude_unset=True))
    except KeyError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc


@router.get("/{entity_id}/comments", dependencies=[Depends(get_current_actor)])
def list_comments(entity_id: str):
    try:
        return store.list_entity_comments(_entity_id(entity_id))
    except KeyError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.post("/{entity_id}/comments", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_comment(entity_id: str, payload: EntityCommentCreate):
    try:
        return store.add_entity_comment(_entity_id(entity_id), payload.model_dump())
    except KeyError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
