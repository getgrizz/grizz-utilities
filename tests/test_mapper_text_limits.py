"""A tag list too long for a 255-character CRM text field is replaced by the top-tags
version, never cut; Long Text fields and CRMs without a limit get the full list.

Run: python -m unittest discover -s tests
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from grizz_enrichment.mapper import apply_mapping, text_limits_for  # noqa: E402

FULL = ", ".join(f"tag-number-{n:03d}" for n in range(40))   # ~560 characters
SHORT = "tag-number-000, tag-number-001, +38 more"
DATA = {"company_tags": FULL, "company_tags_short": SHORT, "company_name": "Example Co"}


class TextLimitTests(unittest.TestCase):
    def test_old_config_gets_top_tags_in_text_field(self):
        limits = text_limits_for("salesforce", {})
        out = apply_mapping(DATA, {"company_tags": "Tags__c", "company_name": "Name__c"}, limits)
        self.assertEqual(out["Tags__c"], SHORT)
        self.assertEqual(out["Name__c"], "Example Co")

    def test_new_config_splits_the_two_fields(self):
        limits = text_limits_for("salesforce", {"long_text_fields": ["Tags_All__c"]})
        out = apply_mapping(DATA, {"company_tags_short": "Tags__c", "company_tags": "Tags_All__c"}, limits)
        self.assertEqual(out, {"Tags__c": SHORT, "Tags_All__c": FULL})

    def test_both_on_one_field_prefers_top_tags(self):
        out = apply_mapping(DATA, {"company_tags": "Tags__c", "company_tags_short": "Tags__c"}, None)
        self.assertEqual(out["Tags__c"], SHORT)

    def test_short_list_passes_unchanged(self):
        limits = text_limits_for("salesforce", {})
        out = apply_mapping({"company_tags": "a, b"}, {"company_tags": "Tags__c"}, limits)
        self.assertEqual(out["Tags__c"], "a, b")

    def test_no_variant_leaves_field_out_never_cut(self):
        limits = text_limits_for("salesforce", {})
        out = apply_mapping({"company_tags": FULL}, {"company_tags": "Tags__c"}, limits)
        self.assertNotIn("Tags__c", out)

    def test_crms_without_a_limit_get_full_list(self):
        for crm in ("hubspot", "attio"):
            out = apply_mapping(DATA, {"company_tags": "grizz_tags"}, text_limits_for(crm, {}))
            self.assertEqual(out["grizz_tags"], FULL, crm)


if __name__ == "__main__":
    unittest.main()
