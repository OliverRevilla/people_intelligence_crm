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
