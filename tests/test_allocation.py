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
