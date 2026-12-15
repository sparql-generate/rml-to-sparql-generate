"""Tests of ci/check_conformance.py: python -m unittest discover -s ci"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from check_conformance import compare  # noqa: E402

BASE = {("rml-core", "RMLTC0001a", ""): "PASS", ("rml-io", "RMLSTC0003", ""): "FAIL"}


class Compare(unittest.TestCase):
    def test_same_results_pass(self):
        self.assertFalse(compare(BASE, {**BASE})[1])

    def test_regression_fails(self):
        r = {**BASE, ("rml-core", "RMLTC0001a", ""): "FAIL"}
        lines, failed = compare(BASE, r)
        self.assertTrue(failed)
        self.assertIn("- rml-core RMLTC0001a: FAIL", lines)

    def test_fix_passes_and_is_reported(self):
        r = {**BASE, ("rml-io", "RMLSTC0003", ""): "PASS"}
        lines, failed = compare(BASE, r)
        self.assertFalse(failed)
        self.assertTrue(any(l.startswith("### Fixed") for l in lines))

    def test_new_failing_case_fails(self):
        r = {**BASE, ("rml-lv", "RMLLVTC0099", ""): "FAIL"}
        self.assertTrue(compare(BASE, r, "latest")[1])

    def test_new_passing_case_passes(self):
        r = {**BASE, ("rml-lv", "RMLLVTC0099", ""): "PASS"}
        self.assertFalse(compare(BASE, r, "latest")[1])

    def test_missing_case_fails_only_with_pinned_suites(self):
        r = {("rml-core", "RMLTC0001a", ""): "PASS"}
        self.assertTrue(compare(BASE, r, "pinned")[1])
        self.assertFalse(compare(BASE, r, "latest")[1])


if __name__ == "__main__":
    unittest.main()
