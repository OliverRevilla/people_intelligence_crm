from uuid import UUID

from people_crm.api.graph import get_graph


def test_graph_contract_denormalizes_relation_labels(monkeypatch):
    entities = [
        {"id": UUID("10000000-0000-0000-0000-000000000001"), "canonical_name": "bot-alma", "entity_type": "Person"},
        {"id": UUID("20000000-0000-0000-0000-000000000001"), "canonical_name": "bot-lumen-labs", "entity_type": "Organization"},
    ]
    assertions = [{"id": UUID("30000000-0000-0000-0000-000000000001"), "subject_id": entities[0]["id"], "object_id": entities[1]["id"], "relation_type": "fundó", "origin": "documentary", "status": "user_confirmed", "confidence": 0.98, "valid_from": None, "valid_to": None}]
    monkeypatch.setattr("people_crm.api.graph.store.list_entities", lambda: entities)
    monkeypatch.setattr("people_crm.api.graph.store.list_assertions", lambda: assertions)
    graph = get_graph()
    assert graph["version"] == "1"
    assert graph["edges"][0]["source_name"] == "bot-alma"
    assert graph["edges"][0]["target_name"] == "bot-lumen-labs"


def test_graph_contract_omits_orphaned_assertions(monkeypatch):
    monkeypatch.setattr("people_crm.api.graph.store.list_entities", list)
    monkeypatch.setattr("people_crm.api.graph.store.list_assertions", lambda: [{"id": UUID(int=1), "subject_id": UUID(int=2), "object_id": UUID(int=3)}])
    assert get_graph()["edges"] == []
