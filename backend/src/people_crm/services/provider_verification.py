"""Minimal provider connectivity checks without returning credentials."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class VerificationResult:
    verified: bool
    status: str
    detail: str


ClientFactory = Callable[..., httpx.AsyncClient]


async def verify_provider(
    provider_key: str,
    credentials: dict[str, str],
    client_factory: ClientFactory = httpx.AsyncClient,
) -> VerificationResult:
    """Run the smallest safe HTTP check supported by each provider."""

    try:
        async with client_factory(timeout=8, headers={"User-Agent": "PeopleIntelligenceCRM/0.1"}) as client:
            if provider_key == "brave":
                response = await client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    params={"q": "people-intelligence-crm", "count": 1},
                    headers={"X-Subscription-Token": credentials["BRAVE_SEARCH_API_KEY"]},
                )
            elif provider_key == "x":
                response = await client.get(
                    "https://api.x.com/2/users/me",
                    headers={"Authorization": f"Bearer {credentials['X_API_BEARER_TOKEN']}"},
                )
            elif provider_key == "reddit":
                response = await client.post(
                    "https://www.reddit.com/api/v1/access_token",
                    data={"grant_type": "client_credentials"},
                    auth=(credentials["REDDIT_CLIENT_ID"], credentials["REDDIT_CLIENT_SECRET"]),
                    headers={"User-Agent": credentials["REDDIT_USER_AGENT"]},
                )
            elif provider_key == "openalex":
                params = {"search": "Ada Lovelace", "per-page": 1}
                if credentials.get("OPENALEX_API_KEY"):
                    params["api_key"] = credentials["OPENALEX_API_KEY"]
                response = await client.get("https://api.openalex.org/authors", params=params)
            elif provider_key == "opencorporates":
                response = await client.get(
                    "https://api.opencorporates.com/v0.4/companies/search",
                    params={"q": "OpenAI", "per_page": 1, "api_token": credentials["OPENCORPORATES_API_KEY"]},
                )
            elif provider_key == "wikidata":
                response = await client.get(
                    "https://query.wikidata.org/sparql",
                    params={"query": "ASK { wd:Q42 ?p ?o }", "format": "json"},
                )
            elif provider_key == "crossref":
                mailto = credentials.get("CROSSREF_MAILTO", "")
                response = await client.get(
                    "https://api.crossref.org/works",
                    params={"query": "Ada Lovelace", "rows": 1},
                    headers={"User-Agent": f"PeopleIntelligenceCRM/0.1 (mailto:{mailto})"},
                )
            else:
                return VerificationResult(False, "unsupported", "No verification adapter is registered")

            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        return VerificationResult(False, "failed", f"Provider returned HTTP {exc.response.status_code}")
    except httpx.RequestError:
        return VerificationResult(False, "failed", "Provider could not be reached")
    except (KeyError, TypeError):
        return VerificationResult(False, "not_configured", "Required provider credentials are not configured")
    except ValueError:
        return VerificationResult(False, "failed", "Provider response was invalid")
    return VerificationResult(True, "verified", "Provider connection verified")
