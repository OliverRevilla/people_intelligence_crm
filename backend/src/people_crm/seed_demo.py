"""Reproducible local demo dataset for the people intelligence CRM."""

import argparse

from people_crm.api.store import Store

PEOPLE = (
    "bot-alma", "bot-bruno", "bot-cora", "bot-dario", "bot-elena", "bot-felix",
    "bot-gala", "bot-hugo", "bot-ines", "bot-julia", "bot-kevin", "bot-lucia",
)
ORGANIZATIONS = ("bot-org-nova", "bot-org-orbit", "bot-org-pulse", "bot-org-lumen")
PROJECTS = ("bot-project-atlas", "bot-project-signal", "bot-project-bridge", "bot-project-aurora")
TOPICS = ("bot-topic-ai", "bot-topic-privacy", "bot-topic-graph", "bot-topic-climate", "bot-topic-health")

SYNTHETIC_SOURCE = "demo://people-intelligence-crm/synthetic-v1"


def synthetic_profile(name: str, index: int) -> dict:
    """Return a clearly labelled, non-real profile for local demos only."""
    first = name.removeprefix("bot-").capitalize()
    email = f"{name}@example.invalid"
    return {
        "synthetic": True,
        "notice": "DATOS FICTICIOS - NO CORRESPONDEN A UNA PERSONA REAL",
        "schema_version": 1,
        "sources": [{"type": "demo", "url": SYNTHETIC_SOURCE, "retrieved_at": "2026-01-15"}],
        "basic_identity": {
            "full_name": f"{first} Botario (Demo)",
            "aliases": [f"{name}-alias", "Identidad sintética"],
            "document": {"type": "DNI-DEMO", "number": f"DEMO-{index:04d}-NO-REAL"},
            "birth_date": f"198{index % 10}-0{(index % 8) + 1}-15",
            "age": 35 + index,
            "birth_place": {"city": "Ciudad Demo", "region": "Región Ficticia", "country": "Perú (demo)"},
            "nationality": ["Peruana (ficticia)"],
            "marital_status": "soltero (demo)",
            "gender": "no especificado (demo)",
            "photo": {"url": "https://example.invalid/assets/synthetic-avatar.png", "is_real": False},
        },
        "location_contact": {
            "current_address": "Av. Imaginaria 123, Ciudad Demo",
            "address_history": ["Jr. Ficticio 456, Ciudad Demo (2018-2022)"],
            "phones": {"personal": "+51 900 000 000", "work": "+51 901 000 000", "fixed": None},
            "emails": {"personal": email, "corporate": f"{name}@corp.example.invalid"},
        },
        "family_relations": {
            "parents": ["Persona Demo A", "Persona Demo B"],
            "partner": None,
            "children": [],
            "close_circle": ["bot-alma", "bot-bruno"] if name not in {"bot-alma", "bot-bruno"} else ["bot-cora"],
        },
        "education_work": {
            "education": [{"institution": "Universidad Ficticia", "degree": "Título Demo", "graduated": 2010 + index % 8}],
            "profession": "Especialista en sistemas sintéticos",
            "current_employer": {"name": "bot-org-nova", "role": "Colaborador demo", "start_date": "2022-01-10"},
            "previous_jobs": [{"company": "Empresa Ficticia S.A.C.", "role": "Analista demo", "exit_reason": "Fin de escenario"}],
            "ownership": [{"company": "Compañía Demo No Real", "role": "Representante ficticio", "registry": "DEMO-SUNARP"}],
        },
        "financial_assets": {
            "tax_id": {"type": "RUC-DEMO", "number": f"20{index:09d}-DEMO", "status": "ficticio"},
            "real_estate": [{"description": "Inmueble demo no registral", "registry": "DEMO-NO-REAL"}],
            "vehicles": [{"plate": f"DEMO-{index:03d}", "description": "Vehículo ficticio"}],
            "credit_history": {"status": "no disponible - escenario sintético", "source": "demo://credit/no-real"},
        },
        "legal_digital_footprint": {
            "criminal_records": {"status": "no real", "case": "DEMO-LEGAL-000"},
            "lawsuits": [{"type": "civil demo", "case": "DEMO-CASE-000", "status": "ficticio"}],
            "sanctions": [{"authority": "Autoridad Demo", "reference": "DEMO-SANCTION-000"}],
            "social_profiles": [
                {"network": "X", "handle": f"@{name}", "url": f"https://social.example.invalid/{name}", "is_real": False},
                {"network": "LinkedIn", "handle": name, "url": f"https://social.example.invalid/{name}/linkedin", "is_real": False},
            ],
            "open_source_mentions": [{"title": "Mención sintética de demostración", "url": f"{SYNTHETIC_SOURCE}/{name}"}],
        },
    }


RELATIONS = (
    ("bot-alma", "bot-org-nova", "WORKS_FOR"),
    ("bot-bruno", "bot-org-nova", "WORKS_FOR"),
    ("bot-cora", "bot-org-orbit", "WORKS_FOR"),
    ("bot-dario", "bot-org-pulse", "WORKS_FOR"),
    ("bot-elena", "bot-org-lumen", "WORKS_FOR"),
    ("bot-felix", "bot-org-orbit", "ADVISES"),
    ("bot-gala", "bot-org-pulse", "LEADS"),
    ("bot-hugo", "bot-org-lumen", "WORKS_FOR"),
    ("bot-ines", "bot-org-nova", "COLLABORATES_WITH"),
    ("bot-julia", "bot-org-orbit", "WORKS_FOR"),
    ("bot-kevin", "bot-org-pulse", "WORKS_FOR"),
    ("bot-lucia", "bot-org-lumen", "WORKS_FOR"),
    ("bot-alma", "bot-project-atlas", "CONTRIBUTES_TO"),
    ("bot-bruno", "bot-project-atlas", "LEADS"),
    ("bot-cora", "bot-project-signal", "CONTRIBUTES_TO"),
    ("bot-dario", "bot-project-signal", "LEADS"),
    ("bot-elena", "bot-project-bridge", "CONTRIBUTES_TO"),
    ("bot-felix", "bot-project-bridge", "REVIEWS"),
    ("bot-gala", "bot-project-aurora", "LEADS"),
    ("bot-hugo", "bot-project-aurora", "CONTRIBUTES_TO"),
    ("bot-project-atlas", "bot-topic-ai", "ABOUT"),
    ("bot-project-atlas", "bot-topic-graph", "ABOUT"),
    ("bot-project-signal", "bot-topic-privacy", "ABOUT"),
    ("bot-project-bridge", "bot-topic-climate", "ABOUT"),
    ("bot-project-aurora", "bot-topic-health", "ABOUT"),
    ("bot-alma", "bot-cora", "COLLABORATES_WITH"),
    ("bot-bruno", "bot-dario", "KNOWS"),
    ("bot-elena", "bot-gala", "KNOWS"),
    ("bot-ines", "bot-julia", "MENTORS"),
    ("bot-kevin", "bot-lucia", "COLLABORATES_WITH"),
)


def seed_demo(store: Store) -> dict[str, int]:
    """Insert the deterministic demo graph and report created/existing items."""
    entities: dict[str, object] = {}
    created_entities = 0
    for name in PEOPLE:
        entities[name], created = store.get_or_create_entity("Person", name)
        created_entities += int(created)
    for name in ORGANIZATIONS:
        entities[name], created = store.get_or_create_entity("Organization", name)
        created_entities += int(created)
    for name in PROJECTS:
        entities[name], created = store.get_or_create_entity("Project", name)
        created_entities += int(created)
    for name in TOPICS:
        entities[name], created = store.get_or_create_entity("Topic", name)
        created_entities += int(created)

    # Upsert by entity id: rerunning the seed refreshes deterministic demo data
    # without creating duplicate profiles or overwriting user-authored fields.
    profiles_seeded = 0
    for index, name in enumerate(PEOPLE, start=1):
        store.update_entity_profile(entities[name].id, {
            "headline": "Perfil sintético de demostración",
            "bio": "DATOS FICTICIOS - NO CORRESPONDEN A UNA PERSONA REAL",
            "location": "Ciudad Demo",
            "organization": "bot-org-nova",
            "role": "Colaborador demo",
            "tags": ["synthetic", "demo", "bot-person"],
            "confidence": 0.0,
            "status": "proposed",
            "extended_data": synthetic_profile(name, index),
        })
        profiles_seeded += 1

    created_assertions = 0
    for subject_name, object_name, relation_type in RELATIONS:
        _, created = store.add_assertion_if_missing({
            "subject_id": entities[subject_name].id,
            "object_id": entities[object_name].id,
            "relation_type": relation_type,
        })
        created_assertions += int(created)
    return {
        "entities_created": created_entities,
        "assertions_created": created_assertions,
        "entities_total": len(PEOPLE) + len(ORGANIZATIONS) + len(PROJECTS) + len(TOPICS),
        "assertions_total": len(RELATIONS),
        "profiles_seeded": profiles_seeded,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed deterministic synthetic CRM graph data")
    parser.add_argument("--database-url", default=None, help="SQLAlchemy database URL; defaults to POSTGRES_DSN")
    args = parser.parse_args()
    result = seed_demo(Store(args.database_url))
    print("Demo seed complete:")
    for key, value in result.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
