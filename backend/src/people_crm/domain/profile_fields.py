"""Allowlisted structured profile fields and sensitivity policy."""

PROFILE_SECTIONS: dict[str, tuple[str, ...]] = {
    # aliases/previous names are represented inside the full_name value.
    "identity": ("full_name", "identity_document", "birth_date", "birth_place", "nationality", "marital_status", "gender", "photo_url"),
    "contact": ("current_address", "address_history", "phones", "emails"),
    "family": ("parents", "partner", "children", "close_circle"),
    "education_work": ("education", "current_occupation", "current_employer", "employment_history", "company_interests"),
    "financial": ("tax_id", "registered_real_estate", "vehicles", "credit_history"),
    "legal_digital": ("criminal_records", "civil_commercial_cases", "administrative_sanctions", "social_profiles", "open_source_mentions"),
}
PROFILE_FIELDS = frozenset(field for fields in PROFILE_SECTIONS.values() for field in fields)
RESTRICTED_FIELDS = frozenset({"identity_document", "birth_date", "birth_place", "marital_status", "gender", "photo_url", "current_address", "address_history", "phones", "emails", "parents", "partner", "children", "tax_id", "registered_real_estate", "vehicles", "credit_history", "criminal_records", "civil_commercial_cases", "administrative_sanctions"})

def default_sensitivity(field: str) -> str:
    return "restricted" if field in RESTRICTED_FIELDS else "internal"
