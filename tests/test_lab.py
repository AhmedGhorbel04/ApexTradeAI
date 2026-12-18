import random
import unittest

import numpy as np

from apex.archive import HOUR, MODEL_START
from apex.lab import DAYS, candidates, intervals, matrix, plans, spans, spreads, tensors, summarize, verify


def data(seed,n=3000):
    rng = random.Random(seed)
    return [(MODEL_START+i*HOUR,100,104,96,100+rng.uniform(-3,3),2000) for i in range(n)]


class LabTests(unittest.TestCase):
    def test_missing_and_unapproved(self):
        with self.assertRaises(ValueError):
            summarize([])
        with self.assertRaises(ValueError):
            verify(dict(summary=dict(version="E1",input="x",champion="blend"),folds=[]),"x")

    def test_embargo_and_boundaries(self):
        for day in DAYS:
            fit,cal,test = spans(day)
            self.assertEqual(fit[1]+24,cal[0])
            self.assertEqual(cal[1]+24,test[0])
            self.assertLessEqual(test[1],260*24)
        with self.assertRaises(ValueError):
            spans(300)

    def test_future_perturbation(self):
        left,right = data(1),data(2)
        fit,_,window = spans(110)
        a = window[0]
        def calculate(rows):
            x = matrix(rows,right)
            tx,_,ty = tensors(rows,x,fit)
            return candidates(tx,ty,x[0][a-48:a-46]),spreads(rows,right,fit,list(range(a,a+2)))[0]
        p,z = calculate(left)
        q,b = calculate(left[:a+1]+data(3)[a+1:])
        np.testing.assert_allclose(z[0],b[0])
        for name in p:
            np.testing.assert_allclose(p[name][0],q[name][0])

    def test_signals_and_veto(self):
        x = np.ones((3,15))
        x[:,13] = -1
        x[:,7] = 0.5
        x[:,8] = 2
        x[:,1] = -1
        plan = plans(x,np.array(["thin","abnormal","bull"]),np.full(3,-3),
                     {"test":np.array([[0.9,0.1]]*3)})
        for values in plan.values():
            self.assertEqual(values.tolist(),[False,False,True])

    def test_intervals(self):
        x = np.ones((360,15))
        y = np.zeros((360,2))
        p = np.ones((360,2))*0.1
        v = intervals(x,y,p,x,y,p)
        self.assertEqual(v["n"],60)
        self.assertEqual(v["scaled"]["coverage"],1)
        self.assertAlmostEqual(v["fixed"]["mean_width"],0.2)
