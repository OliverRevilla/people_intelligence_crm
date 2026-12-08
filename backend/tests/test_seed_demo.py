from pathlib import Path

from sqlalchemy import create_engine, func, select

from people_crm.api.store import Store
from people_crm.infrastructure.postgres import AssertionRecord, Base, EntityRecord
from people_crm.seed_demo import PEOPLE, RELATIONS, seed_demo


def make_store(tmp_path: Path) -> Store:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'seed.db'}"
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return Store(database_url)


def test_seed_creates_reproducible_graph_with_varied_relationships(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    result = seed_demo(store)

    assert result["entities_created"] == 25
    assert result["assertions_created"] == len(RELATIONS)
    assert len(store.list_entities()) == 25
    assert len(store.list_assertions()) == len(RELATIONS)
    assert {entity["canonical_name"] for entity in store.list_entities() if entity["entity_type"] == "Person"} == set(PEOPLE)
    assert {assertion["relation_type"] for assertion in store.list_assertions()} >= {
        "WORKS_FOR", "CONTRIBUTES_TO", "ABOUT", "COLLABORATES_WITH", "KNOWS"
    }


def test_seed_is_idempotent_by_canonical_name_and_relationship_key(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    first = seed_demo(store)
    second = seed_demo(store)

    assert second["entities_created"] == 0
    assert second["assertions_created"] == 0
    assert len(store.list_entities()) == first["entities_total"]
    assert len(store.list_assertions()) == first["assertions_total"]
    with store.sessions() as session:
        assert session.scalar(select(func.count(EntityRecord.id))) == 25
        assert session.scalar(select(func.count(AssertionRecord.id))) == len(RELATIONS)
