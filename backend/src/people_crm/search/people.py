from typing import Any

import httpx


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


async def search_people_external(query: str, limit: int = 5) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for provider, searcher in (("wikidata", search_wikidata), ("openalex", search_openalex)):
        try:
            results.extend(await searcher(query, limit))
        except httpx.HTTPStatusError as exc:
            errors.append({"provider": provider, "error": "http_error", "detail": f"HTTP {exc.response.status_code}"})
        except httpx.RequestError:
            errors.append({"provider": provider, "error": "network_error", "detail": "No se pudo conectar con el proveedor"})
        except (KeyError, ValueError) as exc:
            errors.append({"provider": provider, "error": type(exc).__name__, "detail": "Respuesta inválida del proveedor"})
    return {"query": query, "results": results, "errors": errors, "external": True}
