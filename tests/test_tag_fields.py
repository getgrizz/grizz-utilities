"""company_tags and company_tags_short are two fixed fields, written as mapped and never
swapped; a Salesforce config that maps the full list to a Text field gets a warning.

Run: python -m unittest discover -s tests
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from grizz_enrichment.mapper import apply_mapping, tag_mapping_warning  # noqa: E402

FULL = ", ".join(f"tag-number-{n:03d}" for n in range(40))
SHORT = "tag-number-000, tag-number-001, +38 more"
DATA = {"company_tags": FULL, "company_tags_short": SHORT}


class TagFieldTests(unittest.TestCase):
    def test_fields_written_as_mapped(self):
        out = apply_mapping(DATA, {"company_tags_short": "Tags__c", "company_tags": "Tags_Full__c"})
        self.assertEqual(out, {"Tags__c": SHORT, "Tags_Full__c": FULL})

    def test_old_mapping_is_not_swapped(self):
        self.assertEqual(apply_mapping(DATA, {"company_tags": "Tags__c"}), {"Tags__c": FULL})

    def test_warning_for_full_list_in_text_field(self):
        self.assertIsNotNone(tag_mapping_warning("salesforce", {"field_mapping": {"company_tags": "Tags__c"}}))

    def test_no_warning_when_long_text_or_other_crm(self):
        cfg = {"field_mapping": {"company_tags": "Tags_Full__c"}, "long_text_fields": ["Tags_Full__c"]}
        self.assertIsNone(tag_mapping_warning("salesforce", cfg))
        self.assertIsNone(tag_mapping_warning("hubspot", {"field_mapping": {"company_tags": "grizz_tags"}}))


if __name__ == "__main__":
    unittest.main()
