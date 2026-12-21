import unittest
from pathlib import Path

from extract import extract


def load(filename):
    return Path(__file__).with_name(filename).read_text(encoding="utf-8")


class ContractTests(unittest.TestCase):
    def test_clean(self):
        result = extract(load("clean.txt"))
        self.assertEqual(result["status"], "parsed")
        self.assertEqual(result["fields"]["payment_days"], 30)
        self.assertEqual(result["line_numbers"]["payment_days"], [6])

    def test_conflict(self):
        result = extract(load("conflict.txt"))
        self.assertEqual(result["status"], "review")
        self.assertCountEqual(result["flags"], [
            "missing customer", "duplicate payment_days",
            "renewal_date must follow effective_date"])
        self.assertEqual(result["line_numbers"]["payment_days"], [5, 6])
        for field in ("customer", "payment_days", "renewal_date"):
            self.assertIsNone(result["fields"][field])

    def test_unsupported_terms(self):
        result = extract(load("clean.txt").replace("Net 30", "Upon receipt"))
        self.assertIn("invalid payment_days", result["flags"])

    def test_invalid_calendar_date(self):
        result = extract(load("clean.txt").replace("2027-01-01", "2027-02-29"))
        self.assertIn("invalid renewal_date", result["flags"])

    def test_empty_document(self):
        with self.assertRaises(ValueError):
            extract("")

    def test_unrecognized_text(self):
        result = extract(load("clean.txt") + "\nOther provision")
        self.assertEqual(result["status"], "review")
