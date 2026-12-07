from datetime import date
from uuid import uuid4

import pytest

from people_crm.domain.models import AssertionOrigin, RelationshipAssertion


def test_assertion_rejects_invalid_interval() -> None:
    with pytest.raises(ValueError, match="valid_to"):
        RelationshipAssertion(
            subject_id=uuid4(), object_id=uuid4(), relation_type="WORKS_FOR",
            origin=AssertionOrigin.DOCUMENTARY,
            valid_from=date(2025, 1, 1), valid_to=date(2024, 1, 1),
        )


def test_assertion_rejects_invalid_confidence() -> None:
    with pytest.raises(ValueError, match="confidence"):
        RelationshipAssertion(
            subject_id=uuid4(), object_id=uuid4(), relation_type="WORKS_FOR",
            origin=AssertionOrigin.AI_INFERRED, confidence=1.1,
        )
