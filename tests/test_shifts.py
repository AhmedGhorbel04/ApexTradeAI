import unittest
from unittest.mock import Mock

from apex.shifts import compare,observe
from apex.market import PAIRS


class ShiftTests(unittest.TestCase):
    def test_change_and_degenerate(self):
        seq = [-1,0,1]*80
        self.assertFalse(compare(seq,seq)["changed"])
        other = seq[:180]+[-3*v for v in seq[180:]]
        res = compare(seq,other)
        self.assertEqual(res["changed"],[PAIRS[1]])
        self.assertTrue(res["decoupling"])
        for bad in ([0]*240,[float("inf")]*240,[1]):
            with self.assertRaises(ValueError):
                compare(seq,bad)

    def test_no_imputation(self):
        history = Mock()
        history.bars.return_value = []
        self.assertEqual(observe(history,10**12)["status"],"incomplete")
