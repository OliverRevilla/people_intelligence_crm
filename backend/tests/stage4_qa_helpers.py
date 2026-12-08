"""Small assertions shared by the non-invasive stage 4 QA checks."""


def assert_no_sensitive_value(value: object, *sensitive_values: str) -> None:
    """Ensure a response/error representation does not contain secret material."""
    rendered = str(value)
    for sensitive in sensitive_values:
        assert sensitive not in rendered

