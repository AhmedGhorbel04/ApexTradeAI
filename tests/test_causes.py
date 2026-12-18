import unittest
import numpy as np

from apex.causes import associations,diagnose
from apex.postmortem import describe,markdown
from apex.spreadstudy import cointegration,variance_scores


class CauseTests(unittest.TestCase):
    def test_conflicting_baseline_and_frozen_diagnosis(self):
        y = np.array([[1,0.01],[1,0.001],[0,-0.01],[0,-0.01]])
        p = np.tile([0.75,0.01],(4,1))
        args = y,y,p,y,p,np.array(["bull","bull","thin","bear"])
        out = diagnose(*args,0.3125)
        self.assertEqual((out["alerts"],out["direction_hits"],out["profitable_labels"]),(3,2,1))
        with self.assertRaises(ValueError):
            diagnose(*args,0.1)
        self.assertAlmostEqual(associations(y,y[:,1])[1],1)
        self.assertEqual(associations(np.ones((4,1)),y[:,1])[0],0)

    def test_fixed_spread_and_future_shock(self):
        rng = np.random.default_rng(7)
        x = np.cumsum(rng.normal(0,0.01,300))
        logs = np.array([x,1.5*x+rng.normal(0,0.002,300)])
        before = cointegration(logs,200)
        logs[1,200:] += 1
        after = cointegration(logs,200)
        for k in ("beta","statistic","p"):
            self.assertEqual(before[k],after[k])
        self.assertLess(before["p"],0.05)
        self.assertEqual(variance_scores(np.exp(x),200)["n"],16)
        with self.assertRaises(ValueError):
            cointegration(np.ones((2,300)),200)

    def test_no_false_promotion(self):
        row = dict(net=0.1,fills=1,turnover=1,fees=2,drawdown=0.01,
                   profit_factor=None,completed_trades=0,sharpe_hour=0.1)
        result = describe("A","final","BTC/USDT","sma","SMA",row,row,1)
        self.assertFalse(result["approved"])
        self.assertIn("Weak evidence",markdown([result]))
        self.assertNotIn("None",markdown([result]))
