from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from people_crm.config import settings
from people_crm.identity_access.auth import (
    CSRF_COOKIE,
    SESSION_COOKIE,
    Actor,
    auth_service,
    csrf_dependency,
    current_actor_dependency,
)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=1, max_length=1024)


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _actor_response(actor: Actor) -> dict[str, object]:
    return {"id": actor.id, "username": actor.username, "permissions": sorted(actor.permissions)}


def _set_session_cookies(response: Response, token: str, csrf_token: str) -> None:
    response.set_cookie(SESSION_COOKIE, token, httponly=True, secure=settings.auth_cookie_secure,
                        samesite="lax", max_age=settings.auth_session_idle_seconds, path="/")
    response.set_cookie(CSRF_COOKIE, csrf_token, httponly=False, secure=settings.auth_cookie_secure,
                        samesite="lax", max_age=settings.auth_session_idle_seconds, path="/")


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response) -> dict:
    if not auth_service.configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Local authentication is not configured")
    client_key = request.client.host if request.client else "unknown"
    actor = auth_service.verify_credentials(payload.username, payload.password, client_key)
    token, session = auth_service.create_session(actor)
    _set_session_cookies(response, token, session.csrf_token)
    return {"actor": _actor_response(actor), "csrf_token": session.csrf_token, "session_token": token}


@router.get("/session")
def session(request: Request, actor: Actor = current_actor_dependency) -> dict:
    return {"actor": _actor_response(actor), "csrf_token": request.state.auth_session.csrf_token}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, actor: Actor = csrf_dependency) -> Response:
    del actor
    authorization = request.headers.get("Authorization", "")
    token = authorization.removeprefix("Bearer ").strip() if authorization.startswith("Bearer ") else request.cookies.get(SESSION_COOKIE)
    auth_service.revoke(token)
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
