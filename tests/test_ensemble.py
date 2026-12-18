import unittest
import numpy as np

from apex.ensemble import allocation, combine
from apex.market import PAIRS
from apex.replay import simulate
from apex.archive import START, HOUR


class BlendTests(unittest.TestCase):
    def test_regime_weights_purge_maturing_labels(self):
        from unittest.mock import patch
        from apex.ensemble import weights
        x = np.arange(1000).reshape(-1,1)
        y = np.ones((1000,2))
        scores = {"logistic":np.ones((200,2)), "forest":np.zeros((200,2))}
        with patch("apex.ensemble.fit") as fit, patch("apex.ensemble.predict",return_value=scores) as predict:
            rank = weights((x,y,np.repeat("trend",1000)))
            self.assertEqual(fit.call_args.args[0][-1,0],793)
            self.assertEqual(predict.call_args.args[1][0,0],800)
            self.assertGreater(rank["trend"],0.5)

    def test_abstain_and_concentration(self):
        vol = dict.fromkeys(PAIRS, 0.001)
        error = dict.fromkeys(PAIRS, 0.1)
        self.assertFalse(sum(allocation(vol, vol, error, 1).values()))
        weights = allocation(dict.fromkeys(PAIRS, 0.1), vol, error, 0.8)
        self.assertLessEqual(sum(weights.values()), 0.074)
        self.assertLessEqual(max(weights.values()), 0.049)

    def test_blend_fallback(self):
        preds = dict(logistic=np.ones((2,4)), forest=np.zeros((2,4)))
        result = combine(preds, ["bull", "new"], {"bull":0.7})
        np.testing.assert_allclose(result["adaptive"][:,0], [0.7,0.5])

    def test_extra_execution_bar(self):
        rows = [(START+i*HOUR, 100, 101, 99, 100, 2000) for i in range(50)]
        sim = simulate(PAIRS[0], rows, "adaptive", 21, 50, targets={25:True})
        self.assertEqual(sim["fills"][0][0], rows[27][0])
        self.assertLess(sim["net_marked_return"], 0)
