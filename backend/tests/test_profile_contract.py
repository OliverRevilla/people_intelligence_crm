from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from people_crm.api.profile_contract import (
    CommentAuthor,
    CommentAuthorRole,
    CommentCreate,
    CommentResponse,
    PersonProfileContract,
    PersonProfileResponse,
    PersonProfileUpdate,
)

PERSON_ID = UUID("10000000-0000-0000-0000-000000000001")


def test_bot_person_can_load_empty_profile_and_empty_comment_timeline() -> None:
    contract = PersonProfileContract(
        profile=PersonProfileResponse(
            entity_id=PERSON_ID,
            canonical_name="bot-alma",
            entity_type="Person",
        )
    )

    assert contract.profile.canonical_name == "bot-alma"
    assert contract.profile.version == 0
    assert contract.comments == []


def test_profile_update_is_editable_without_allowing_identity_changes() -> None:
    update = PersonProfileUpdate(
        display_name="Alma Bot",
        summary="Perfil sintético para validar el grafo.",
        aliases=["Alma"],
        tags=["synthetic", "research"],
    )

    assert update.display_name == "Alma Bot"
    with pytest.raises(ValidationError):
        PersonProfileUpdate.model_validate({"canonical_name": "bot-otra-persona"})


def test_owner_comment_has_server_resolved_author_and_rejects_arbitrary_author() -> None:
    created = CommentCreate(body="Revisar sus conexiones con bot-cora.")
    comment = CommentResponse(
        id=uuid4(),
        entity_id=PERSON_ID,
        body=created.body,
        author=CommentAuthor(id="owner", label="Owner", role=CommentAuthorRole.OWNER),
        created_at=datetime.now(UTC),
    )

    assert comment.author.role == CommentAuthorRole.OWNER
    with pytest.raises(ValidationError):
        CommentCreate.model_validate({"body": "forged", "author_id": "attacker"})


def test_future_agent_comment_is_representable_but_author_role_is_typed() -> None:
    comment = CommentResponse(
        id=uuid4(),
        entity_id=PERSON_ID,
        body="La relación aparece en dos fuentes autorizadas.",
        author=CommentAuthor(id="agent:research-01", label="Research Agent 01", role=CommentAuthorRole.AGENT),
        created_at=datetime.now(UTC),
    )

    assert comment.author.role == CommentAuthorRole.AGENT
    with pytest.raises(ValidationError):
        CommentAuthor(id="agent:research-01", label="Research Agent 01", role="owner", arbitrary="x")
