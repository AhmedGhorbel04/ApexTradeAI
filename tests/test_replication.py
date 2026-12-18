import unittest
from unittest.mock import patch

from apex.replication import discrepancy,reconstruct,reconstruct_signals


class ReplicationTests(unittest.TestCase):
    def test_rebuild_lagged_forecast_and_detect_changed_outcome(self):
        rows = [(1704067200000+i*3600000,100,101,99,100,100000) for i in range(33)]
        score = dict(n=1,forecasts=[.6],outcomes=[False],signals=1,brier=.36)
        targets = reconstruct_signals(rows,{24:"bull"},0,33,6,score)
        self.assertEqual(targets,set(range(24,30)))
        result = reconstruct(rows,"BTC/USDT",0,"forecast",1,stop=33,targets=targets)
        self.assertEqual(result["fills"],2)
        self.assertFalse(result["unresolved"])
        with self.assertRaises(ValueError):
            reconstruct_signals(rows,{24:"bull"},0,33,6,dict(score,outcomes=[True]))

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
