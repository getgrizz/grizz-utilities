"""Linking a contact to its CRM account when its company was merged into another."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from run import _parent_account  # noqa: E402


class ParentAccountTests(unittest.TestCase):
    def test_current_id_first(self):
        self.assertEqual(_parent_account("GCnew", "GCold", {"GCnew": "a1", "GCold": "a2"}, set()), "a1")

    def test_falls_back_to_merged_away_id(self):
        self.assertEqual(_parent_account("GCnew", "GCold", {"GCold": "a2"}, set()), "a2")

    def test_ambiguous_current_id_links_nothing(self):
        self.assertIsNone(_parent_account("GCnew", "GCold", {"GCold": "a2"}, {"GCnew"}))

    def test_ambiguous_merged_id_links_nothing(self):
        self.assertIsNone(_parent_account("GCnew", "GCold", {}, {"GCold"}))

    def test_no_merge_no_hit(self):
        self.assertIsNone(_parent_account("GCnew", None, {}, set()))
        self.assertEqual(_parent_account("GCnew", None, {"GCnew": "a1"}, set()), "a1")


if __name__ == "__main__":
    unittest.main()
