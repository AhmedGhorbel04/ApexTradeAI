import unittest
import numpy as np

from apex.reinforcement import (END,FIRST,HOUR,PAIRS,WINDOWS,checked,partition,
                               normalized,request,score,split)


class AgentTests(unittest.TestCase):
    first = WINDOWS["Y1"]

    def data(self):
        return {p:[[self.first+i*HOUR,100,101,99,100,1000] for i in range(END)]
                for p in PAIRS}

    def test_quarantine(self):
        t = self.first
        rows = [r+[r[0]+HOUR-1] for r in self.data()[PAIRS[0]][:3]]
        rows[1][-1] = t+HOUR
        good,bad = partition(rows,t)
        self.assertEqual([r[0] for r in good],[t,t+2*HOUR])
        self.assertEqual(bad,[[t+HOUR,t+HOUR]])
        for group in (rows[::-1],rows+rows[:1],[rows[1]]):
            with self.assertRaises(ValueError):
                checked(group,t,1 if len(group)==1 else 3)

    def test_joint_gap_and_purge(self):
        data = self.data()
        data[PAIRS[1]].pop(FIRST+13)
        train,test = split(data,self.first,PAIRS[0])
        self.assertLess(train[-1][0]+13,960)
        self.assertGreater(test[0][0]-48,FIRST+13)
        self.assertEqual((test[0][0]-FIRST)%14,0)
        self.assertEqual(score(PAIRS[0],test,[False]*len(test),2)["net"],0)
        with self.assertRaises(ValueError):
            score(PAIRS[0],test,[],1)

    def test_scaler_and_requests(self):
        train = [(1,[1],0),(2,[3],0)]
        a,b = normalized(train,[(3,[20],0)])
        np.testing.assert_array_equal(a[:,0],[-1,1])
        self.assertEqual(b.item(),18)
        self.assertTrue(request([.55],True))
        self.assertFalse(request([.54],True))
        for value in (np.nan,2,-1,.2):
            with self.assertRaises(ValueError):
                request(value,False)
