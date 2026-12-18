import unittest
from unittest.mock import patch

from apex.replication import discrepancy,reconstruct


class ReplicationTests(unittest.TestCase):
    def test_manual_constant_and_veto(self):
        rows = [(1704067200000+i*3600000,100,101,99,100,100000) for i in range(1200)]
        result = reconstruct(rows,"BTC/USDT",0,"hold",1)
        self.assertEqual(result["fills"],1)
        self.assertTrue(result["unresolved"])
        self.assertAlmostEqual(result["net"],-0.049*0.0034)
        with patch("apex.replication.authorize",return_value=(0,"halt")) as veto:
            self.assertEqual(reconstruct(rows,"BTC/USDT",0,"hold",1)["fills"],0)
            self.assertEqual(veto.call_count,1176)

    def test_disagreement(self):
        base = dict(fills=0,fees=0,turnover=0,drawdown=0,net=0,unresolved=False)
        for bad in [dict(fills=1),dict(net=1e-8),dict(fees=float("nan")),dict(unresolved=True)]:
            with self.assertRaises(ValueError):
                discrepancy(base,dict(base,**bad))
