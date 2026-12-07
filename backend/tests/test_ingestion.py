from uuid import uuid4

import pytest

from people_crm.domain.ingestion import EvidenceCandidate, identity_match_kind, validate_evidence


def test_evidence_quote_must_match_source() -> None:
    candidate = EvidenceCandidate(uuid4(), "Ana trabaja aquí", 0, 16)
    validate_evidence("Ana trabaja aquí", candidate)
    with pytest.raises(ValueError, match="does not match"):
        validate_evidence("Ana trabaja allá", candidate)


def test_same_name_is_only_a_possible_match() -> None:
    assert identity_match_kind("  Ana  Torres ", ["Ana Torres"]) == "possible_match"
    assert identity_match_kind("Ana Torres", ["Bruno Silva"]) == "no_match"
