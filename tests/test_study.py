import unittest
from apex.study import block_test, passive, metrics
from apex.market import PAIRS
from apex.archive import START, HOUR
from apex.replay import simulate


class TestStudy(unittest.TestCase):
    def test_costs(self):
        self.assertLess(passive(1, 1, 2), passive(1, 1, 1))
        self.assertTrue(-0.004 < passive(1, 1, 1) < -0.003)
        rows = [(START + i * HOUR, 100, 101, 99, 100, 10000) for i in range(100)]
        sim = simulate(PAIRS[0], rows, "hold", 21, 100)
        stats, changes = metrics(sim, rows, 21, 100, 1)
        self.assertLess(stats["net"], sim["net_marked_return"])
        self.assertEqual(len(changes), 79)
        self.assertAlmostEqual(stats["fills_per_hour"], 1/79)

    def test_bootstrap(self):
        self.assertEqual(block_test([0.0]*1000, 24), 1)
        self.assertAlmostEqual(block_test([0.01]*1000, 24), 1/2001)
        with self.assertRaises(ValueError):
            block_test([0]*100, 24)
