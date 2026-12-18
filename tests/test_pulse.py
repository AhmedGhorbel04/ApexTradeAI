import copy
import unittest

from apex.market import DAY, MINUTE
from apex.pulse import compare


def points(size=12):
    data = []
    for i in range(3):
        t = DAY+(i-2)*5*MINUTE
        universe = {f"A{k}USDT":dict(price=100,volume=2000000,depth=5000,spread=1,width=.05,end=t)
                    for k in range(size)}
        data.append(dict(observed_ms=t,universe=universe))
    return data


class PulseTests(unittest.TestCase):
    def test_rotation_uses_only_common_cohort(self):
        x = points()
        x[1]["universe"]["A0USDT"].update(price=101)
        x[2]["universe"]["A0USDT"].update(price=102)
        x[2]["universe"]["A2USDT"].update(price=103,volume=2100000)
        x[0]["universe"].pop("A3USDT")
        stats = compare(x,DAY)["breadth"]
        self.assertAlmostEqual(stats["advancing"],2/11)
        self.assertAlmostEqual(stats["membership"],11/12)
        self.assertEqual(stats["new_leaders"],1)
        self.assertEqual(stats["retained"],1)
        self.assertEqual(stats["confirmations"],1)

    def test_confirms_and_preserves(self):
        x = points()
        self.assertEqual(compare(x,DAY)["watch"],[])
        item = x[-1]["universe"]["A1USDT"]
        item.update(price=101)
        self.assertFalse(compare(x,DAY)["watch"])
        item.update(volume=2200000)
        before = copy.deepcopy(x)
        self.assertEqual(compare(x,DAY)["watch"][0]["symbol"],"A1USDT")
        self.assertEqual(before,x)
        item.update(depth=1200)
        self.assertFalse(compare(x,DAY)["watch"])
        self.assertEqual(compare(x,DAY)["thin"],1)

    def test_missing_future_and_thin_samples(self):
        for sample,at in ((points(),DAY-1),(points(),DAY+8*MINUTE),(points()[:2],DAY),(points(9),DAY)):
            self.assertEqual(compare(sample,at)["status"],"insufficient")
        data = points()
        data[0]["universe"].pop("A0USDT")
        data[2]["universe"]["A1USDT"]["end"] += 1000
        self.assertEqual(compare(data,DAY)["comparable"],10)

    def test_anomalous_market(self):
        data = points()
        data[-1]["universe"]["A0USDT"].update(price=250,volume=4000000)
        data[-1]["universe"]["A1USDT"].update(price=90)
        report = compare(data,DAY)
        self.assertEqual(report["falling"],1)
        self.assertFalse(report["watch"])
