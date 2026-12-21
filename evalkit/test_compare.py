import json
import unittest
from pathlib import Path

from compare import score


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("tickets.json").read_text(encoding="utf-8"))

    def test_sample_metrics(self):
        results = score(self.data)
        self.assertEqual(results["fixture-a"], dict(
            questions=5, correct=3, accuracy_pct=60.0, median_ms=120,
            p95_ms=600, total_usd=0.0001, missed_ids=["t4", "t5"]))
        self.assertEqual(results["fixture-b"]["correct"], 5)

    def test_order_independent_and_normalized(self):
        expected = score(self.data)
        self.data["responses"][0]["answer"] = "  Billing  "
        self.data["responses"].reverse()
        self.assertEqual(score(self.data), expected)

    def test_missing_response(self):
        self.data["responses"].pop()
        with self.assertRaisesRegex(ValueError, "Missing"):
            score(self.data)

    def test_duplicate(self):
        self.data["responses"].append(self.data["responses"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score(self.data)

    def test_invalid_measurements(self):
        for column, bad in [("latency_ms", -1), ("cost_microusd", True)]:
            with self.subTest(column=column):
                row = self.data["responses"][0]
                previous, row[column] = row[column], bad
                with self.assertRaises(ValueError):
                    score(self.data)
                row[column] = previous
