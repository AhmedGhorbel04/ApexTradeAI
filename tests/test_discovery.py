import unittest
from unittest.mock import patch

from apex.discovery import BUDGET, hypotheses, rule, discover, index_summary
from apex.market import PAIRS


class DiscoveryTests(unittest.TestCase):
    def test_no_false_recovery(self):
        with self.assertRaisesRegex(ValueError,"Changed discovery evidence"):
            index_summary(None,dict(summary=dict(dataset="other")),"expected")

    def test_budget(self):
        from unittest.mock import MagicMock
        self.assertEqual(len(set(hypotheses()))*len(PAIRS),BUDGET)
        with patch("apex.discovery.hypotheses",return_value=[None]*25):
            h = MagicMock()
            h.storage.root.__truediv__.return_value.__truediv__.return_value.exists.return_value = False
            with self.assertRaises(ValueError):
                discover(h)

    def test_rule(self):
        x = [1]*15
        self.assertTrue(rule(("trend",0.8,True),(x,"bull","normal")))
        for params in hypotheses():
            self.assertFalse(rule(params,(x,"abnormal","high")))
        with self.assertRaises(ValueError):
            rule(("unknown",0.5,False),(x,"bull","low"))
