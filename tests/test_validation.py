import unittest

from apex.validation import holm, split, summarize


class ValidationTests(unittest.TestCase):
    def test_purge(self):
        train, score = split(100, 50, 90, 10, 12)
        self.assertLess(train[-1]+10, 50)
        self.assertEqual(score[0], 62)
        self.assertEqual(score[-1], 89)
        with self.assertRaises(ValueError):
            split(100, 50, 90, 10, 9)

    def test_holm(self):
        self.assertEqual(holm([0.5, 0.01, 0.04]), [0.5, 0.03, 0.08])
        self.assertEqual(holm([0.6, 0.6]), [1, 1])
        with self.assertRaises(ValueError):
            holm([float("nan")])

    def test_round_trips(self):
        sim = dict(returns=[0.1, -0.1, 0, 0], fills=[
            (1, 2, 10, 1), (2, -1, 12, 1), (3, -1, 14, 1), (4, 1, 10, 1)])
        rows = [(1, 10, 14, 10, 11, 1)] * 4
        result = summarize(sim, rows, 0, 4)
        self.assertEqual(result["realized_pnl"], 3)
        self.assertEqual(result["completed_trades"], 1)
        self.assertIsNone(result["profit_factor"])
        self.assertAlmostEqual(result["passive_price_change"], 0.1)
        self.assertEqual(result["sharpe_minute"], 0)
