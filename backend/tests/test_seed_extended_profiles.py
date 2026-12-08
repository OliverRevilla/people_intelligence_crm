from pathlib import Path

from sqlalchemy import create_engine, func, select

from people_crm.api.store import Store
from people_crm.infrastructure.postgres import Base, EntityProfileRecord
from people_crm.seed_demo import PEOPLE, seed_demo


def make_store(tmp_path: Path) -> Store:
    url = f"sqlite+pysqlite:///{tmp_path / 'extended.db'}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    return Store(url)


def test_seed_populates_explicitly_synthetic_extended_profile(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    seed_demo(store)
    person = next(item for item in store.list_entities() if item["canonical_name"] == PEOPLE[0])
    profile = store.get_entity_profile(person["id"])
    data = profile["extended_data"]

    assert data["synthetic"] is True
    assert "NO CORRESPONDEN" in data["notice"]
    assert data["sources"][0]["type"] == "demo"
    assert data["basic_identity"]["document"]["number"].startswith("DEMO-")
    assert data["location_contact"]["emails"]["personal"].endswith("@example.invalid")
    assert data["financial_assets"]["tax_id"]["status"] == "ficticio"


def test_extended_profile_seed_is_idempotent(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    first = seed_demo(store)
    second = seed_demo(store)

    assert first["profiles_seeded"] == len(PEOPLE)
    assert second["profiles_seeded"] == len(PEOPLE)
    with store.sessions() as session:
        assert session.scalar(select(func.count()).select_from(EntityProfileRecord)) == len(PEOPLE)
        assert len(session.scalars(select(EntityProfileRecord)).all()) == len(PEOPLE)
