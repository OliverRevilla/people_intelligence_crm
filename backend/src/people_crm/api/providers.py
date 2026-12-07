import os
from dataclasses import asdict, dataclass

from fastapi import APIRouter


@dataclass(frozen=True)
class ProviderStatus:
    key: str
    name: str
    requires_api_key: bool
    configured: bool
    verified: bool
    note: str


PROVIDERS = (
    ("wikidata", "Wikidata", False, "SPARQL público; sin API key"),
    ("crossref", "Crossref", False, "Usar email del investigador en mailto"),
    ("openalex", "OpenAlex", True, "Uso básico sin key; key gratuita para mayor cuota"),
    ("opencorporates", "OpenCorporates", True, "Requiere token de API"),
)


router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


@router.get("/providers")
def list_provider_status() -> dict:
    providers = []
    for key, name, requires_key, note in PROVIDERS:
        configured = bool(os.getenv(f"{key.upper()}_API_KEY"))
        providers.append(asdict(ProviderStatus(key, name, requires_key, configured, False, note)))
    return {"providers": providers, "secret_policy": "keys are server-side only"}
