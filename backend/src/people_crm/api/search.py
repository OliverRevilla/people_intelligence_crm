from fastapi import APIRouter, Depends, Query

from people_crm.api.store import store
from people_crm.identity_access.auth import get_current_actor
from people_crm.search.people import search_people_external

router = APIRouter(prefix="/api/v1/search", tags=["search"])


@router.get("/people", dependencies=[Depends(get_current_actor)])
async def search_people(q: str = Query(min_length=2, max_length=120), limit: int = Query(default=5, ge=1, le=20), providers: str | None = Query(default=None)) -> dict:
    local = [{"source": "local", "external_id": str(entity["id"]), "name": entity["canonical_name"],
              "entity_type": entity["entity_type"], "verification_status": "local"}
             for entity in store.list_entities() if q.casefold() in entity["canonical_name"].casefold()]
    if local:
        return {"query": q, "results": local, "external": False, "fallback_used": False, "errors": []}
    selected = {item.strip().lower() for item in providers.split(",")} if providers else None
    external = await search_people_external(q, limit, selected)
    external["fallback_used"] = True
    return external
