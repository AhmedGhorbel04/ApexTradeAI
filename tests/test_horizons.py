import unittest
import numpy as np

from apex.horizons import forecast,learn_mix,training_indices


class HorizonsTests(unittest.TestCase):
    def test_purge_and_regime_support(self):
        self.assertEqual(training_indices((48,100))[-1]+24,99)
        pred = np.tile([0.1,0.4,0.9],(80,1))
        weights = learn_mix(pred,np.ones(80),np.array(["bull"]*41+["thin"]*39))
        self.assertEqual(list(weights),["bull"])
        self.assertAlmostEqual(sum(weights["bull"]),1)
        self.assertGreater(weights["bull"][2],weights["bull"][1])

    def test_suffix_cannot_change_selection_or_earlier_decisions(self):
        rng = np.random.default_rng(12)
        x = rng.normal(size=(3840-48,15))
        z = np.full(len(x),"trend")
        peer = np.zeros_like(x)
        price = np.exp(rng.normal(size=3840).cumsum()*0.01)
        first,info = forecast((x,z),peer,price,110)
        x[3000-48:] *= -10
        price[3000:] *= 10
        later,new = forecast((x,z),peer,price,110)
        for key in ("mix","products"):
            self.assertEqual(info[key],new[key])
        self.assertEqual(28,len(info["products"]["scores"]))
        for name in first:
            self.assertTrue(all(first[name][i]==later[name][i] for i in first[name] if i<3000))
        self.assertGreater(sum(first["rotation"].values()),0)
