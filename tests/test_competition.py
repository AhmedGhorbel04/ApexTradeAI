import unittest
import numpy as np
from threadpoolctl import threadpool_limits

from apex.competition import DAYS, PAIRS, NAMES, estimate, leaderboard


class CompetitionTests(unittest.TestCase):
    def test_training_only(self):
        with threadpool_limits(limits=1):
            x = np.random.default_rng(1).normal(size=(200,4))
            y = np.column_stack((x[:,0]>0,x[:,1]))
            a = estimate("hist",x[:150],y[:150],x)
            x[190:] += 1000
            b = estimate("hist",x[:150],y[:150],x)
            np.testing.assert_array_equal(a[:190],b[:190])

    def test_no_promotion_even_with_ideal_development_scores(self):
        def trial():
            return dict(brier=0,mae=0,seconds=1,base={"net":0.1},stress={"net":0.05},
                        p=0.001,uncertainty={"fixed":{"coverage":1}})
        folds = [dict(pair=p,day=d,reference=0.25,prevalence=0.25,
                      models={k:trial() for k in NAMES}) for p in PAIRS for d in DAYS]
        with self.assertRaises(ValueError):
            leaderboard(folds[:-1])
        result = leaderboard(folds)
        self.assertEqual(result["approved"],[])
        self.assertEqual(result["champion"],"cash")
        self.assertAlmostEqual(folds[0]["models"]["hist"]["adjusted"],0.018)
