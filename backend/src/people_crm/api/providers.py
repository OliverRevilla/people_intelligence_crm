from __future__ import annotations

import os
from dataclasses import asdict, dataclass

from fastapi import APIRouter, Depends, HTTPException, status

from people_crm.api.schemas import ProviderCredentialsUpdate
from people_crm.config import settings
from people_crm.identity_access.auth import get_current_actor, require_csrf
from people_crm.infrastructure.provider_secrets import LocalEnvSecretStore, ProviderSecretStore
from people_crm.services.provider_verification import VerificationResult, verify_provider


@dataclass(frozen=True)
class ProviderDefinition:
    key: str
    name: str
    credentials: tuple[str, ...]
    required_credentials: tuple[str, ...]
    requires_api_key: bool
    note: str


PROVIDERS = (
    ProviderDefinition("wikidata", "Wikidata", (), (), False, "SPARQL público; sin API key"),
    ProviderDefinition(
        "crossref", "Crossref", ("CROSSREF_MAILTO",), (), False,
        "API pública; email recomendado para polite pool",
    ),
    ProviderDefinition(
        "openalex", "OpenAlex", ("OPENALEX_API_KEY",), (), False,
        "Uso básico sin key; key opcional para mayor cuota",
    ),
    ProviderDefinition(
        "opencorporates", "OpenCorporates", ("OPENCORPORATES_API_KEY",),
        ("OPENCORPORATES_API_KEY",), True, "Requiere token de API",
    ),
    ProviderDefinition(
        "brave", "Brave Search", ("BRAVE_SEARCH_API_KEY",), ("BRAVE_SEARCH_API_KEY",), True,
        "Buscador web general; requiere suscripción",
    ),
    ProviderDefinition(
        "x", "X", ("X_API_BEARER_TOKEN",), ("X_API_BEARER_TOKEN",), True,
        "Búsqueda de publicaciones según acceso de la cuenta",
    ),
    ProviderDefinition(
        "reddit", "Reddit", ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT"),
        ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT"), True,
        "OAuth de aplicación; respeta límites y políticas de Reddit",
    ),
)
PROVIDER_BY_KEY = {provider.key: provider for provider in PROVIDERS}


@dataclass(frozen=True)
class ProviderStatus:
    key: str
    name: str
    requires_api_key: bool
    configured: bool
    verified: bool
    note: str
    allowed_credentials: tuple[str, ...]


router = APIRouter(prefix="/api/v1/settings", tags=["settings"])
secret_store: ProviderSecretStore = LocalEnvSecretStore()


def _definition_or_404(provider_key: str) -> ProviderDefinition:
    try:
        return PROVIDER_BY_KEY[provider_key]
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown provider") from exc


def _provider_status(provider: ProviderDefinition) -> dict:
    configured = len(secret_store.configured(provider.required_credentials)) == len(provider.required_credentials)
    return asdict(
        ProviderStatus(
            provider.key,
            provider.name,
            provider.requires_api_key,
            configured,
            False,
            provider.note,
            provider.credentials,
        )
    )


@router.get("/providers", dependencies=[Depends(get_current_actor)])
def list_provider_status() -> dict:
    return {
        "providers": [_provider_status(provider) for provider in PROVIDERS],
        "secret_policy": "keys are server-side only",
        "write_policy": "local .env.local is writable only when APP_ENV=development",
    }


@router.post("/providers/{provider_key}/credentials", status_code=status.HTTP_200_OK, dependencies=[Depends(require_csrf)])
def save_provider_credentials(provider_key: str, payload: ProviderCredentialsUpdate) -> dict:
    provider = _definition_or_404(provider_key)
    if settings.app_env != "development":
        raise HTTPException(
            status_code=403,
            detail="Local provider credential writes require APP_ENV=development",
        )

    unknown = sorted(set(payload.credentials) - set(provider.credentials))
    if unknown:
        raise HTTPException(status_code=422, detail="Credential is not allowlisted for this provider")
    if not provider.credentials:
        raise HTTPException(status_code=422, detail="This provider does not accept credentials")

    secret_store.set_many(payload.credentials)
    for name, value in payload.credentials.items():
        os.environ[name] = value
        setting_name = name.lower()
        if hasattr(settings, setting_name):
            setattr(settings, setting_name, value)
    configured = len(secret_store.configured(provider.required_credentials)) == len(provider.required_credentials)
    return {
        "provider": provider.key,
        "configured": configured,
        "stored_credentials": sorted(payload.credentials),
        "secret_policy": "keys are server-side only",
    }


@router.post("/providers/{provider_key}/verify", dependencies=[Depends(require_csrf)])
async def verify_provider_connection(provider_key: str) -> dict:
    provider = _definition_or_404(provider_key)
    missing = [name for name in provider.required_credentials if not secret_store.get(name)]
    if missing:
        result = VerificationResult(False, "not_configured", "Required provider credentials are not configured")
    else:
        credentials = {name: secret_store.get(name) or "" for name in provider.credentials}
        result = await verify_provider(provider.key, credentials)
    return {"provider": provider.key, **asdict(result), "secret_policy": "keys are server-side only"}
