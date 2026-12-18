import unittest

from apex.venues import STEP, investigate, parse


class VenueTests(unittest.TestCase):
    def test_provisional_inactive_and_wrong_pair(self):
        raw = [[i*300,"10","10","10","10","10","12",int(i!=2)] for i in range(1,5)]
        payload = dict(error=[],result={"XBTUSDT":raw,"last":1})
        out = parse(payload,"BTC/USDT",601*STEP)
        self.assertEqual([r[0] for r in out],[STEP,3*STEP])
        with self.assertRaises(ValueError):
            parse(payload,"ETH/USDT",601*STEP)
        raw[2][0] = raw[0][0]
        with self.assertRaises(ValueError):
            parse(payload,"BTC/USDT",601*STEP)

    def test_delayed_hurdle_and_missing(self):
        local = [[i*STEP,100,100,100,100,5] for i in range(1,601)]
        remote = [r.copy() for r in local]
        remote[372][2] = remote[372][4] = 105
        out = investigate(local,remote,601*STEP)
        self.assertEqual(out["events"],1)
        self.assertEqual(out["converged"],1)
        self.assertEqual(out["above_hurdle"],0)
        remote[373][2] = remote[373][4] = 104
        later = investigate(local,remote,601*STEP)
        self.assertEqual(later["above_stress"],1)
        self.assertEqual(later["center_bps"],out["center_bps"])
        self.assertEqual(investigate(local,remote[:250],601*STEP)["status"],"insufficient")
