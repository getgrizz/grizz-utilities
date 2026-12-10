"""Apply Grizz field mappings to produce CRM update payloads."""


# Written even when empty unless config.yaml sets `write_empty` (an empty list opts out): tags
# Grizz no longer reports for a company are cleared from the CRM instead of lingering. The default
# applies to CRMs where an empty value is known to clear a field; others opt in via config.
DEFAULT_WRITE_EMPTY = ("company_tags", "company_tags_short")
_DEFAULT_WRITE_EMPTY_CRMS = ("salesforce", "hubspot")


def write_empty_fields(crm: str, crm_config: dict) -> tuple:
    """The Grizz fields to write even when empty, from config.yaml `write_empty`."""
    if "write_empty" in (crm_config or {}):
        return tuple(crm_config.get("write_empty") or ())
    return DEFAULT_WRITE_EMPTY if crm in _DEFAULT_WRITE_EMPTY_CRMS else ()


def apply_mapping(grizz_data: dict, field_mapping: dict, write_empty=()) -> dict:
    """Map Grizz result fields to CRM field names.

    Args:
        grizz_data:    The results dict returned by the Grizz API.
        field_mapping: Dict of {grizz_field: crm_field} from config.yaml.
        write_empty:   Grizz fields (config.yaml `write_empty`) written as "" when Grizz has no
                       value, so the CRM clears a value Grizz no longer reports.

    Returns:
        Dict of {crm_field: value} containing the fields present and non-empty in
        grizz_data, plus every mapped `write_empty` field.
    """
    always = set(write_empty or ())
    updates = {}
    for grizz_field, crm_field in field_mapping.items():
        value = grizz_data.get(grizz_field)
        if value is not None and value != "":
            updates[crm_field] = value
        elif grizz_field in always:
            updates[crm_field] = ""
    return updates


def tag_mapping_warning(crm: str, crm_config: dict) -> str | None:
    """A config check, run once at the start of a write: company_tags is the full tag list and
    can outgrow a 255-character Salesforce Text field, and a value too long for its field fails
    the whole record.  Values are never changed; this only says how to fix the mapping.
    A field listed under `long_text_fields` in config.yaml is fine."""
    if crm != "salesforce":
        return None
    field = (crm_config.get("field_mapping") or {}).get("company_tags")
    if not field or field in set(crm_config.get("long_text_fields") or []):
        return None
    return (f"company_tags (the full tag list) is mapped to {field}, which isn't listed under "
            f"long_text_fields. If {field} is a Long Text field, add it to long_text_fields. "
            f"Otherwise: a Salesforce Text field holds 255 characters, and an account whose tags "
            f"are longer will fail to update. Map company_tags to a Long Text field (setup creates "
            f"Grizz_Company_Tags_Full__c), list it under long_text_fields, and map "
            f"company_tags_short (the top tags, at most 255 characters) to the Text field. "
            f"See config.example.yaml.")
