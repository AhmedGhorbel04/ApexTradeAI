from dataclasses import replace
import unittest
from apex.market import Quote
from apex.opportunities import Estimate, rank, loop_return
from apex.relative import spreads


class OpportunityTests(unittest.TestCase):
    def test_gates(self):
        good = Estimate("sample",0.01,0.7,0.01,0.002,2e6,2e4,5,10,5,0.02,0.8,0.7,0.3,1,20,True)
        for changes in [dict(independent=False),dict(success=0.5),dict(uncertainty=0.02),
                        dict(expected=float("nan")),dict(correlation=-2),dict(age_ms=18000),
                        dict(depth=10),dict(fee_bps=100)]:
            self.assertEqual(rank([replace(good,**changes)]),[])
        scores = rank([replace(good,correlation=0.99),good])
        self.assertGreater(scores[0]["score"],scores[1]["score"])

    def test_discrepancy_and_depth(self):
        a,b,c = Quote(1000,99,100,100,100),Quote(1000,0.49,0.5,100,100),Quote(1000,50.01,51,100,100)
        self.assertLess(loop_return(a,b,c,10),0)
        self.assertIsNone(loop_return(a,b,c,1000))
        self.assertIsNone(loop_return(a,b,replace(c,observed_ms=5000),10))

    def test_estimation_is_past_only(self):
        x = list(range(200))
        y = [2*v+v%2 for v in x]
        before,beta = spreads(x,y,120)
        y[-1]=100000
        after,slope = spreads(x,y,120)
        self.assertEqual(before[:-1],after[:-1])
        self.assertEqual(beta,slope)
