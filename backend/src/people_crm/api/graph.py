from fastapi import APIRouter, Depends

from people_crm.api.store import store
from people_crm.identity_access.auth import get_current_actor

router = APIRouter(prefix="/api/v1/graph", tags=["graph"])


@router.get("", dependencies=[Depends(get_current_actor)])
def get_graph() -> dict:
    """Return the UI graph contract with denormalized labels and edge metadata."""
    entities = store.list_entities()
    by_id = {str(entity["id"]): entity for entity in entities}
    edges = []
    for assertion in store.list_assertions():
        subject = by_id.get(str(assertion["subject_id"]))
        target = by_id.get(str(assertion["object_id"]))
        if subject is None or target is None:
            continue
        edges.append(
            {
                "id": assertion["id"],
                "source": assertion["subject_id"],
                "target": assertion["object_id"],
                "relation_type": assertion["relation_type"],
                "origin": assertion["origin"],
                "status": assertion["status"],
                "publication_status": assertion.get("publication_status", "pending_review"),
                "confidence": assertion.get("confidence"),
                "provenance": assertion.get("provenance", []),
                "valid_from": assertion.get("valid_from"),
                "valid_to": assertion.get("valid_to"),
                "source_name": subject["canonical_name"],
                "target_name": target["canonical_name"],
            }
        )
    return {"version": "1", "nodes": entities, "edges": edges}
