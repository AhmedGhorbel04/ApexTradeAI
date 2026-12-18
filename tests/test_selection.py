import unittest
import numpy as np

from apex.selection import deflated,sharpes,symmetric


class SelectionTests(unittest.TestCase):
    def test_consistent_winner(self):
        x = np.tile([-0.001,0.001],80)
        cohort = np.column_stack((x+0.002,x,x-0.002))
        result = symmetric(cohort,8)
        self.assertEqual(result["splits"],70)
        self.assertEqual(result["pbo"],0)
        self.assertAlmostEqual(sharpes(cohort)[1],0)
        self.assertEqual(deflated(cohort)["winner"],0)

    def test_reversal_and_ties(self):
        x = np.tile([-1.,1.],80)+np.repeat([0.25,-0.25],80)
        a = np.column_stack((x,-x,x))
        p = symmetric(a,8)
        self.assertEqual(p["pbo"],1)
        self.assertEqual(p,symmetric(a[:,[1,2,0]],8))
        self.assertEqual(deflated(np.zeros((200,4)))["status"],"degenerate")

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            symmetric(np.zeros((159,4)),8)
        with self.assertRaises(ValueError):
            deflated(np.full((160,3),np.nan))
        with self.assertRaises(ValueError):
            sharpes(np.ones((100,3)))
