from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hmac import compare_digest
from threading import Lock

from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash

from people_crm.config import settings

SESSION_COOKIE = "people_crm_session"
CSRF_COOKIE = "people_crm_csrf"
CSRF_HEADER = "X-CSRF-Token"
password_hash = PasswordHash.recommended()


@dataclass(frozen=True)
class Actor:
    id: str
    username: str
    permissions: frozenset[str]


@dataclass
class Session:
    actor: Actor
    csrf_token: str
    created_at: datetime
    last_seen_at: datetime


class AuthService:
    """In-process opaque sessions for the local single-owner deployment."""

    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}
        self._failures: dict[str, list[datetime]] = {}
        self._lock = Lock()

    def configured(self) -> bool:
        return bool(settings.auth_username and settings.auth_password_hash)

    def verify_credentials(self, username: str, candidate: str, client_key: str) -> Actor:
        now = datetime.now(UTC)
        key = f"{username.casefold()}:{client_key}"
        with self._lock:
            recent = [stamp for stamp in self._failures.get(key, []) if stamp > now - timedelta(minutes=15)]
            self._failures[key] = recent
            if len(recent) >= 5:
                raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many login attempts", headers={"Retry-After": "900"})

        valid = username == settings.auth_username and self._verify_password(candidate)
        if not valid:
            with self._lock:
                self._failures.setdefault(key, []).append(now)
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
        with self._lock:
            self._failures.pop(key, None)
        return Actor("owner", username, frozenset({
            "graph:read", "graph:write", "assertion:propose", "assertion:review",
            "source:read", "source:write", "investigation:run", "investigation:read", "audit:read",
        }))

    def _verify_password(self, candidate: str) -> bool:
        if not settings.auth_password_hash:
            return False
        try:
            return password_hash.verify(candidate, settings.auth_password_hash)
        except (TypeError, ValueError):
            return False

    def create_session(self, actor: Actor) -> tuple[str, Session]:
        now = datetime.now(UTC)
        token = secrets.token_urlsafe(32)
        session = Session(actor, secrets.token_urlsafe(32), now, now)
        with self._lock:
            self._sessions[token] = session
        return token, session

    def get_session(self, token: str | None) -> Session | None:
        if not token:
            return None
        now = datetime.now(UTC)
        with self._lock:
            session = self._sessions.get(token)
            if session is None:
                return None
            if now - session.last_seen_at > timedelta(seconds=settings.auth_session_idle_seconds) or now - session.created_at > timedelta(seconds=settings.auth_session_absolute_seconds):
                self._sessions.pop(token, None)
                return None
            session.last_seen_at = now
            return session

    def revoke(self, token: str | None) -> None:
        if token:
            with self._lock:
                self._sessions.pop(token, None)

    def csrf_valid(self, request: Request, session: Session) -> bool:
        header = request.headers.get(CSRF_HEADER)
        if request.headers.get("Authorization", "").startswith("Bearer "):
            return bool(header and compare_digest(header, session.csrf_token))
        cookie = request.cookies.get(CSRF_COOKIE)
        return bool(header and cookie and compare_digest(header, cookie) and compare_digest(header, session.csrf_token))


auth_service = AuthService()


def get_current_actor(request: Request) -> Actor:
    authorization = request.headers.get("Authorization", "")
    token = authorization.removeprefix("Bearer ").strip() if authorization.startswith("Bearer ") else request.cookies.get(SESSION_COOKIE)
    session = auth_service.get_session(token)
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required", headers={"WWW-Authenticate": "Session"})
    request.state.auth_session = session
    return session.actor


current_actor_dependency = Depends(get_current_actor)


def require_csrf(request: Request, actor: Actor = current_actor_dependency) -> Actor:
    if not auth_service.csrf_valid(request, request.state.auth_session):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "CSRF validation failed")
    return actor


csrf_dependency = Depends(require_csrf)
