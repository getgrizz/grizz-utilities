"""Apply Grizz field mappings to produce CRM update payloads."""


# Grizz fields with a variant built to fit a length-limited CRM text field.  When a mapping
# sends the long field to a field that can't hold it, the variant is written instead.
CAPPED_VARIANTS: dict[str, str] = {
    "company_tags": "company_tags_short",
}

# CRM text-field limits.  Salesforce Text fields hold 255 characters, and one over-long value
# fails the whole record.  A CRM section in config.yaml can override `text_max_length` and
# list `long_text_fields` (Long Text Area fields, exempt from the limit).
_DEFAULT_TEXT_MAX_LENGTH: dict[str, int] = {"salesforce": 255}


def text_limits_for(crm: str, crm_config: dict) -> dict | None:
    """Text limits for `apply_mapping`, from config.yaml with the CRM's default limit."""
    max_len = crm_config.get("text_max_length", _DEFAULT_TEXT_MAX_LENGTH.get(crm))
    if max_len is None:
        return None
    return {"max_len": int(max_len), "long_fields": set(crm_config.get("long_text_fields") or [])}


def apply_mapping(grizz_data: dict, field_mapping: dict, text_limits: dict | None = None) -> dict:
    """Map Grizz result fields to CRM field names.

    Args:
        grizz_data:    The results dict returned by the Grizz API.
        field_mapping: Dict of {grizz_field: crm_field} from config.yaml.

    Returns:
        Dict of {crm_field: value} containing only fields that are present
        and non-None in grizz_data.
    """
    updates = {}
    for grizz_field, crm_field in field_mapping.items():
        value = grizz_data.get(grizz_field)
        if value is not None and value != "":
            updates[crm_field] = value
    return _fit_capped_values(updates, grizz_data, field_mapping, text_limits)


def _fit_capped_values(updates: dict, grizz_data: dict, field_mapping: dict,
                       text_limits: dict | None) -> dict:
    """Swap in a capped variant (CAPPED_VARIANTS) when the long value would not fit its CRM
    field, or when the long field and its variant are mapped to the same field.  Never cuts
    a value: with no variant available the field is left out of this write."""
    for long_key, short_key in CAPPED_VARIANTS.items():
        crm_field = field_mapping.get(long_key)
        if not crm_field or crm_field not in updates:
            continue
        shared = field_mapping.get(short_key) == crm_field
        too_long = (text_limits is not None
                    and crm_field not in text_limits["long_fields"]
                    and len(str(updates[crm_field])) > text_limits["max_len"])
        if shared or too_long:
            short = grizz_data.get(short_key)
            if short not in (None, ""):
                updates[crm_field] = short
            else:
                updates.pop(crm_field, None)
    return updates
