import unittest

import numpy as np

from apex.calibration import challenge, delayed, score, summary


class DelayedTests(unittest.TestCase):
    def test_maturity_and_prefix(self):
        initial = list(range(50))
        args = initial,[0.5]*22
        base = delayed(*args,[0]*22,[0]*22)
        late = delayed(*args,[0]*10+[100]*12,[0]*10+[1]*12)
        np.testing.assert_array_equal(base[:12],late[:12])
        self.assertLess(base[12,0],late[12,0])
        self.assertLess(base[-1,1],late[-1,1])
        np.testing.assert_equal(base[:2,0],0.5)

    def test_score_and_tails(self):
        loss,stats = score(np.asarray([-2,-1,0,1,3]),1.0)
        self.assertEqual(stats["coverage"],0.6)
        self.assertEqual(stats["lower"],1)
        self.assertEqual(stats["upper"],1)
        np.testing.assert_array_equal(loss,[22,2,2,2,42])
        self.assertEqual(challenge(np.zeros(195),np.ones(195))["p"],1)

    def test_malformed_data(self):
        for invalid in (float("nan"),-1,1.01):
            with self.assertRaises(ValueError):
                delayed([0]*50,[invalid],[0],[1])
        with self.assertRaises(ValueError):
            delayed([0]*50,[0.5]*3,[0]*2,[1]*3)
        with self.assertRaises(ValueError):
            summary([])
