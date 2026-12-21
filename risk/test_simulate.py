import unittest

from simulate import Rules, evaluate, simulate


class RiskTests(unittest.TestCase):
    def test_drawdown_from_peak(self):
        path = [400, -400, -300, -300]
        self.assertEqual(evaluate(path, Rules(days=4)), ("drawdown", 4))
        self.assertEqual(evaluate(path, Rules(days=4, mode="fixed")), ("timeout", 4))

    def test_daily_limit_takes_priority(self):
        self.assertEqual(evaluate([-500], Rules(drawdown=500)), ("daily_loss", 1))

    def test_pass_stops_immediately(self):
        self.assertEqual(evaluate([750, 750, -900], Rules()), ("pass", 2))

    def test_fee_per_observed_pass(self):
        result = simulate(Rules(), trials=10, win_rate=1)
        self.assertEqual(result["fees_per_observed_pass_usd"], 80)
        self.assertEqual(result["total_fees_usd"], 800)
        self.assertIsNone(simulate(Rules(), 10, win_rate=0)["fees_per_observed_pass_usd"])

    def test_reproducible_complete_counts(self):
        result = simulate(Rules(), 250)
        self.assertEqual(result, simulate(Rules(), 250))
        self.assertEqual(sum(result["outcomes"].values()), 250)

    def test_reject_incomplete_or_invalid_input(self):
        with self.assertRaises(ValueError):
            evaluate([100], Rules())
        with self.assertRaises(ValueError):
            simulate(Rules(), win_rate=1.1)
        with self.assertRaises(ValueError):
            Rules(fee=-2)
