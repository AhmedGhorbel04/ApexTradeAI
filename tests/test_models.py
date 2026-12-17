import random
import unittest

import numpy as np

from apex.archive import HOUR, START
from apex.models import HORIZON, labels, prepare, score


def synthetic():
    rng = random.Random(42)
    return [(START+i*HOUR, 100, 103, 97, 100+rng.random(), 1000) for i in range(750)]


class ModelTests(unittest.TestCase):
    def test_purging(self):
        rows = synthetic()
        data = labels(rows, 48, 600)
        self.assertEqual(len(data), 600-48-HORIZON)
        self.assertAlmostEqual(data[-1,1], rows[599][4]/rows[593][4]-1)

    def test_observation_isolation(self):
        rows = synthetic()
        pred, _, _, _ = prepare((rows, rows), 600)
        rows[625] = (rows[625][0], 100, 200, 90, 180, 200)
        changed, _, _, _ = prepare((rows, rows), 600)
        for name in pred:
            np.testing.assert_allclose(pred[name][0], changed[name][0], rtol=0, atol=1e-12)
            self.assertTrue(np.isfinite(pred[name]).all())

    def test_score(self):
        truth = np.array([[1.,0.,0.,0.],[0.,0.,0.,0.]])
        result = score(truth, truth)
        self.assertEqual(result["ece"], 0)
        self.assertEqual(result["brier"], 0)
