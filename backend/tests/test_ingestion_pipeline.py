import pytest

from people_crm.domain.pipeline import (
    RawRecord,
    normalize_record,
    require_source_permission,
    resolve_identity,
)


def test_pipeline_normalizes_and_hashes_raw_record():
    candidate = normalize_record(RawRecord("manual", "1", {"full_name": "  Ana   Lima "}, "raw"))
    assert candidate.identity_key == "ana lima"
    assert len(candidate.content_hash) == 64
    assert candidate.status == "pending_review"


def test_pipeline_requires_review_before_identity_write():
    candidate = normalize_record(RawRecord("openalex", "a-1", {"name": "Ana Lima"}, "raw"))
    assert resolve_identity(candidate, ["Ana Lima"]) == "ana lima"
    assert candidate.status == "pending_review"


def test_disabled_source_is_rejected():
    with pytest.raises(PermissionError, match="not enabled"):
        require_source_permission("sunat", {"manual", "openalex"})

