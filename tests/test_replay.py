import unittest

from apex.market import MINUTE, PAIRS
from apex.replay import evaluate, simulate
from apex.risk import Account, authorize

T = 20000 * 1440 * MINUTE
PAIR = PAIRS[0]


def rows(n=720):
    return [(T + i*MINUTE, 100, 101, 99, 100, 1000) for i in range(n)]


class ReplayTests(unittest.TestCase):
    def test_cost_and_cash(self):
        self.assertEqual(simulate(PAIR, rows(), "cash", 21, 200)["net_marked_return"], 0)
        normal, stress = [simulate(PAIR, rows(), "hold", 21, 200, k) for k in (1, 2)]
        self.assertEqual(len(normal["fills"]), 1)
        self.assertLess(stress["net_marked_return"], normal["net_marked_return"])
        self.assertLess(normal["net_marked_return"], 0)

    def test_delayed_signal(self):
        data = rows()
        data[20] = (T+20*MINUTE, 100, 101, 99, 101, 1000)
        result = simulate(PAIR, data, "sma", 21, 100)
        self.assertEqual(result["fills"][0][0], T+22*MINUTE)
        self.assertEqual(result["fills"][1][0], T+23*MINUTE)
        data[150] = (T+150*MINUTE, 100, 200, 90, 200, 1000)
        self.assertEqual(simulate(PAIR, data, "sma", 21, 100), result)

    def test_unfillable(self):
        data = rows()
        for high, volume in ((100, 100), (101, 0), (200, 1000)):
            data[21] = (T+21*MINUTE, high if high == 200 else 100, high, 99, 100, volume)
            self.assertFalse(simulate(PAIR, data, "hold", 21, 22)["fills"])

    def test_split_and_gap(self):
        data = rows()
        results = evaluate(PAIR, data)["trials"]
        self.assertEqual(len(results), 16)
        self.assertLess(results[0]["last"], results[-1]["start"])
        with self.assertRaises(ValueError):
            evaluate(PAIR, rows(721)[:50] + rows(721)[51:])

    def test_risk_veto(self):
        state = Account(10000, 0, 10000, 10000)
        for bad in [dict(halted=True), dict(spread_bps=16), dict(volume=0),
                    dict(mark=float("nan")), dict(pair="UNKNOWN"), dict(timestamp=T+1),
                    dict(state=Account(9800, 0, 10000, 10000)),
                    dict(state=Account(10000, 0, 10000, 10000, last_fill=T-MINUTE))]:
            args = dict(pair=PAIR, state=state, timestamp=T, mark=100, target=True,
                        spread_bps=5, volume=1000) | bad
            self.assertEqual(authorize(**args)[0], 0)
        full = Account(9500, 5, 10000, 10000, entry=100)
        self.assertLess(authorize(PAIR, full, T, 90, True, 5, 1000)[0], 0)
