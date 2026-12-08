import pytest
from pydantic import ValidationError

from people_crm.api.schemas import EntityProfilePatch
from people_crm.domain.profile_fields import PROFILE_FIELDS, RESTRICTED_FIELDS


def test_profile_schema_has_all_requested_fields_and_policy():
    assert len(PROFILE_FIELDS) == 30
    payload = EntityProfilePatch(structured_data={
        "full_name": {"value": {"current": "bot-ana", "aliases": ["Ana Bot"]}},
        "identity_document": {"value": "DUMMY-001"},
    })
    assert payload.structured_data["identity_document"].sensitivity is None
    assert "identity_document" in RESTRICTED_FIELDS


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        EntityProfilePatch(structured_data={"secret_extra": {"value": "x"}})


def test_metadata_is_validated():
    with pytest.raises(ValidationError):
        EntityProfilePatch(structured_data={"emails": {"value": [], "confidence": 2}})
