import unittest
import numpy as np

from apex.evolution import generate, fires, funding, episode
from apex.archive import HOUR


class EvolutionTests(unittest.TestCase):
    def test_positive_funding_still_uses_veto(self):
        from unittest.mock import patch
        seq = [[(i+1)*HOUR,10,11,9,10,100000] for i in range(100)]
        args = [seq,seq],48,[0.4,0.3],[{46:True},{46:True}],1
        filled = episode(*args)
        self.assertEqual(filled["fills"],4)
        self.assertEqual(filled["unresolved"],0)
        self.assertLess(filled["net"],0)
        with patch("apex.replay.authorize",return_value=(0,"halt")) as veto:
            self.assertEqual(episode(*args)["fills"],0)
            self.assertEqual(veto.call_count,48)

    def test_controlled_search_and_no_edge(self):
        x = np.random.default_rng(2).normal(size=(500,15))
        y = np.zeros((500,2))
        self.assertIsNone(generate(x,y)["selected"])
        with self.assertRaisesRegex(ValueError,"already tested"):
            def reject(*args):
                raise ValueError("already tested")
            generate(x,y,reject)
        y[:,1] = 0.02
        result = generate(x,y)
        self.assertEqual((len(result["parents"]),len(result["mutations"])),(12,3))
        chosen = result["selected"]
        initial = fires(x,chosen)
        x[250:] *= -10
        np.testing.assert_array_equal(initial[:250],fires(x,chosen)[:250])

    def test_funding_is_causal_and_capital_bounded(self):
        seq = [[(i+1)*HOUR,10,11,9,10+i%3/10,1e6] for i in range(1500)]
        signal = dict(edge=0.004,error=0.001)
        args = [signal,dict(edge=0,error=1)]
        before = funding([seq,seq],1450,args)
        self.assertGreater(before[0],0)
        self.assertLessEqual(before[0],0.8)
        self.assertEqual(before[1],0)
        seq[1449][4] = 10000
        self.assertEqual(before,funding([seq,seq],1450,args))
        for w in ([1,0],[0.8,0.4],[-1,0],[float("nan"),0]):
            with self.assertRaises(ValueError):
                episode([seq,seq],1450,w,[{},{}],1)
