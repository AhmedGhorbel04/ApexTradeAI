import unittest

from apex.allocation import policy,weights,episode,compare
from apex.archive import HOUR,START


class PortfolioTests(unittest.TestCase):
    def test_closed_form(self):
        p = policy(0.0004,0.0001,0)
        self.assertAlmostEqual(p["minimum_variance"][0],0.2)
        self.assertAlmostEqual(p["parity"][0],1/3)
        self.assertLess(sum(p["target"]),1)
        with self.assertRaises(ValueError):
            policy(1,1,2)
        with self.assertRaises(ValueError):
            episode([],100,(0.7,0.7),1)

    def test_causality_and_cost(self):
        rows = [(START+i*HOUR,100,101,99,100+i%3*0.05,2000) for i in range(1490)]
        before = weights((rows,rows),1464)
        result = episode((rows,rows),1464,(0.5,0.5),1)
        self.assertLess(result["net"],0)
        self.assertEqual(result["fills"],4)
        self.assertEqual(result["unresolved"],0)
        rows[1463] = (START+1463*HOUR,100,110,99,109,2000)
        self.assertEqual(before,weights((rows,rows),1464))

    def test_no_promotion_on_ties(self):
        entries = [dict(base=dict(net=0,unresolved=0),stress=dict(net=0,unresolved=0))]*90
        self.assertFalse(compare(dict(equal=entries,parity=entries))["parity"]["follow_up"])

    def test_cash_aware_joint_cap(self):
        from apex.allocation import solve
        scores = (.014,.011)
        risks = (.053,.035)
        weights = solve(scores,risks,(.9,.8),.8)
        self.assertLessEqual(max(weights),.049)
        self.assertLessEqual(sum(weights),.074+1e-12)
        self.assertGreater(sum(weights),0)
        self.assertEqual(weights,solve(scores,risks,(.9,.8),-.8))
        def utility(x,y):
            risk = sum(w*v for w,v in zip((x,y),risks))**2-.4*x*y*risks[0]*risks[1]
            return x*scores[0]+y*scores[1]-50*risk if risk<=.003**2 else -1
        self.assertAlmostEqual(utility(*weights),max(utility(a/1000,b/1000)
            for a in range(50) for b in range(50) if a+b<=74))
        self.assertEqual(solve((0.,0.),risks,(.04,.04),.5),(0.,0.))
        with self.assertRaises(ValueError):
            solve(scores,risks,(.9,.8),float("nan"))

    def test_independent_veto_and_cost_stress(self):
        from dataclasses import replace
        from unittest.mock import Mock,patch
        from apex.allocation import PAIRS,diagnostic
        from apex.opportunities import Estimate
        now = 1800000000000
        estimates = [Estimate(p,.017,.75,.01,.001,2e6,2e4,4,10,5,.003,.9,.9,.4,1,10,True)
                     for p in PAIRS]
        snap = dict(complete=True,cutoff_ms=now,pairs={p:dict(complete=True,quote=dict(
            observed_ms=now,bid=100,ask=100.01,bid_qty=400,ask_qty=400)) for p in PAIRS})
        db = Mock()
        def total(items,halt=False):
            return sum(diagnostic(db,"fixture",items,snap,now,halt).values())
        self.assertEqual(total(estimates),0)
        with patch("apex.guard.APPROVED",frozenset({"fixture"})):
            self.assertAlmostEqual(total(estimates),.074)
            self.assertEqual(total(estimates,True),0)
            self.assertEqual(total([replace(x,expected=.006) for x in estimates]),0)
            self.assertEqual(total([replace(x,independent=False) for x in estimates]),0)
            self.assertEqual(total([estimates[0]]*2),0)
            self.assertEqual(total([estimates[0],replace(estimates[1],correlation=.1)]),0)
            self.assertEqual(total([replace(x,age_ms=16000) for x in estimates]),0)
            db.execute.return_value.fetchone.return_value = None
            self.assertEqual(total(estimates),0)
