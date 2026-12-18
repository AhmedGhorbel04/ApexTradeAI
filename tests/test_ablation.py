import unittest

import numpy as np

from apex.ablation import regimes,summary,losses


class AblationTests(unittest.TestCase):
    def test_cluster_isolation(self):
        x = np.random.default_rng(42).normal(size=(400,15))
        expected = regimes(x,200)
        x[270:] = 1000
        np.testing.assert_array_equal(regimes(x,200)[:270],expected[:270])
        np.testing.assert_equal(expected[:,:3].sum(axis=1),1)
        self.assertLessEqual(abs(expected[:,3]).max(),1)

    def test_constant_probability(self):
        x = np.ones((100,2))
        y = np.tile([0,1],50)
        loss,ece = losses(x,y,x,y)
        self.assertAlmostEqual(loss.mean(),0.25)
        self.assertAlmostEqual(ece,0)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            summary([])
        with self.assertRaises(ValueError):
            regimes(np.zeros((100,15)),99)
