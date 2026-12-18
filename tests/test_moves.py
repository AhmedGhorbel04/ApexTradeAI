import unittest

from apex.archive import HOUR,MODEL_START
from apex.market import PAIRS
from apex.moves import counts,episode


class MoveTests(unittest.TestCase):
    def test_intraday_high_not_fill(self):
        rows = [(MODEL_START+i*HOUR,100,101,99,100,5000) for i in range(72)]
        normal = episode(PAIRS[0],rows,2)
        rows[-1] = (rows[-1][0],100,125,99,100,5000)
        spike = episode(PAIRS[0],rows,2)
        self.assertEqual(spike["realized"],normal["realized"])
        self.assertLess(spike["deployed_return"],0)
        self.assertEqual(counts([spike])["thresholds"]["10"],dict(asset_high=1,asset_close=0,deployed=0,account=0))
        self.assertLess(episode(PAIRS[0],rows,2,2)["realized"],spike["realized"])

    def test_unfilled(self):
        rows = [(MODEL_START+i*HOUR,100,100,100,100,0) for i in range(72)]
        result = episode(PAIRS[0],rows,2)
        self.assertIsNone(result["deployed_return"])
        self.assertEqual(counts([result])["closed"],0)
