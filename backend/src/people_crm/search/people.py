import asyncio
from typing import Any

import httpx

from people_crm.config import settings
from people_crm.search.adapters import (
    BraveSearchAdapter,
    ProviderNotConfiguredError,
    RedditOAuthSearchAdapter,
    XRecentSearchAdapter,
)


def _provider_error(provider: str, exc: Exception) -> dict[str, str]:
    if isinstance(exc, ProviderNotConfiguredError):
        return {"provider": provider, "error": "not_configured", "detail": "Proveedor no configurado"}
    if isinstance(exc, httpx.TimeoutException):
        return {"provider": provider, "error": "timeout", "detail": "El proveedor agotó el tiempo de espera"}
    if isinstance(exc, httpx.HTTPStatusError):
        return {"provider": provider, "error": "http_error", "detail": f"HTTP {exc.response.status_code}"}
    if isinstance(exc, httpx.RequestError):
        return {"provider": provider, "error": "network_error", "detail": "No se pudo conectar con el proveedor"}
    if isinstance(exc, (KeyError, TypeError, ValueError)):
        return {"provider": provider, "error": "invalid_response", "detail": "Respuesta inválida del proveedor"}
    return {"provider": provider, "error": "provider_error", "detail": "Error inesperado del proveedor"}


async def search_wikidata(query: str, limit: int = 5) -> list[dict[str, Any]]:
    sparql = f"""
    SELECT ?person ?personLabel ?description WHERE {{
      ?person wdt:P31 wd:Q5; rdfs:label ?label.
      FILTER(CONTAINS(LCASE(STR(?label)), LCASE({query!r})))
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en". }}
    }} LIMIT {limit}
    """
    async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "PeopleIntelligenceCRM/0.1"}) as client:
        response = await client.get("https://query.wikidata.org/sparql", params={"query": sparql, "format": "json"})
        response.raise_for_status()
        rows = response.json().get("results", {}).get("bindings", [])
    return [{"source": "wikidata", "external_id": row["person"]["value"].rsplit("/", 1)[-1],
             "name": row.get("personLabel", {}).get("value", query),
             "description": row.get("description", {}).get("value"), "verification_status": "unreviewed"} for row in rows]


async def search_openalex(query: str, limit: int = 5) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "PeopleIntelligenceCRM/0.1"}) as client:
        response = await client.get("https://api.openalex.org/authors", params={"search": query, "per-page": limit})
        response.raise_for_status()
        rows = response.json().get("results", [])
    return [{"source": "openalex", "external_id": row["id"].rsplit("/", 1)[-1],
             "name": row.get("display_name", query), "description": row.get("last_known_institutions", []),
             "works_count": row.get("works_count", 0), "verification_status": "unreviewed"} for row in rows]


async def search_people_external(query: str, limit: int = 5, allowed_providers: set[str] | None = None) -> dict[str, Any]:
    searches = [
        ("wikidata", search_wikidata(query, limit)),
        ("openalex", search_openalex(query, limit)),
        (
            "brave",
            BraveSearchAdapter(
                settings.brave_search_api_key,
                timeout_seconds=settings.search_timeout_seconds,
            ).search(query, limit),
        ),
        (
            "x",
            XRecentSearchAdapter(
                settings.x_api_bearer_token,
                timeout_seconds=settings.search_timeout_seconds,
            ).search(query, limit),
        ),
        (
            "reddit",
            RedditOAuthSearchAdapter(
                settings.reddit_client_id,
                settings.reddit_client_secret,
                settings.reddit_user_agent,
                timeout_seconds=settings.search_timeout_seconds,
            ).search(query, limit),
        ),
    ]
    searches = [(provider, search) for provider, search in searches if allowed_providers is None or provider in allowed_providers]
    responses = await asyncio.gather(*(search for _, search in searches), return_exceptions=True)
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for (provider, _), response in zip(searches, responses, strict=True):
        if isinstance(response, BaseException):
            if not isinstance(response, Exception):
                raise response
            errors.append(_provider_error(provider, response))
        else:
            results.extend(response)
    return {"query": query, "results": results, "errors": errors, "external": True}
