import pytest
from pwdlib import PasswordHash

from people_crm.config import settings
from people_crm.identity_access.auth import auth_service


@pytest.fixture(autouse=True)
def configured_local_owner(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "auth_username", "owner")
    monkeypatch.setattr(settings, "auth_password_hash", PasswordHash.recommended().hash("correct horse"))
    auth_service._sessions.clear()
    auth_service._failures.clear()
    yield
    auth_service._sessions.clear()
    auth_service._failures.clear()
