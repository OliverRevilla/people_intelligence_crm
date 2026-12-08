from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine

from people_crm.api import exploration
from people_crm.api.exploration import Filters, Review, SaveSearch
from people_crm.api.store import Store
from people_crm.infrastructure.postgres import Base


def test_local_filters_and_saved_candidate_review(tmp_path: Path, monkeypatch) -> None:
    url = f"sqlite+pysqlite:///{tmp_path / 'explore.db'}"
    Base.metadata.create_all(create_engine(url))
    store = Store(url)
    monkeypatch.setattr(exploration, "store", store)
    alma = store.add_entity("Person", "bot-alma")
    store.add_entity("Person", "bot-bruno")
    store.update_entity_profile(alma.id, {"structured_data": {
        "education": {"value": "Universidad Ficticia", "source": "demo://university", "sensitivity": "restricted"},
        "current_address": {"value": "Lima Demo", "source": "demo://residence", "sensitivity": "restricted"},
    }, "confidence": 0.8})
    filters = Filters(education="ficticia", residence="lima", min_confidence=0.7)
    assert [row["name"] for row in exploration.find_people(filters)] == ["bot-alma"]
    assert exploration.find_people(Filters(education="inexistente")) == []
    saved = exploration.save_search(SaveSearch(name="Perfiles demo", filters=filters))
    candidates = exploration.search_results(saved["id"])
    assert len(candidates) == 1 and candidates[0]["status"] == "candidate"
    reviewed = exploration.review_candidate(candidates[0]["id"], Review(action="confirmed"))
    assert reviewed["status"] == "confirmed"
    with pytest.raises(HTTPException) as error:
        exploration.review_candidate(candidates[0]["id"], Review(action="rejected"))
    assert error.value.status_code == 409
