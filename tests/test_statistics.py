import unittest

from apex.statistics import block_risk


class SimulationTests(unittest.TestCase):
    def test_cash(self):
        result = block_risk([0] * 90, paths=200)
        self.assertEqual(result["var95"], 0)
        self.assertEqual(result["ruin_probability"], 0)
        self.assertEqual(result["loss_probability"], {1: 0, 7: 0, 30: 0})

    def test_losses(self):
        result = block_risk([-0.03] * 90, paths=200)
        self.assertAlmostEqual(result["cvar95"], 1 - 0.97**30)
        self.assertEqual(result["ruin_probability"], 1)
        self.assertEqual(result["drawdown_over_5pct"], 1)
        self.assertEqual(result["longest_loss_run95"], 30)

    def test_reproducible(self):
        daily = [-0.04, 0.01, 0.02] * 50
        result = block_risk(daily, paths=200)
        self.assertEqual(result, block_risk(daily, paths=200))
        self.assertGreaterEqual(result["cvar95"], result["var95"])

    def test_reject_short_or_corrupt(self):
        for data in ([0] * 89, [float("nan")] * 90, [-1.1] * 90):
            with self.assertRaises(ValueError):
                block_risk(data)
