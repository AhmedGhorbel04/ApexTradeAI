import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from apex.forward import START, END, COUNT, FILTERS, check, compare, lift, review, selected
from apex.storage import Policy, Storage


def point(t=START):
    universe = {str(k):dict(price=100,spread=1,width=0.1,depth=1000,
                            move=0.05 if k==0 else 0,end=t) for k in range(5)}
    return dict(observed_ms=t,filters=FILTERS,universe=universe,watchlist=[dict(symbol="0")])


class ForwardTests(unittest.TestCase):
    def test_membership(self):
        left,right = point(),point()
        self.assertEqual(selected(left,"full"),["0"])
        right["universe"]["0"]["price"] = 101
        self.assertAlmostEqual(lift(left,right,"full")["excess"],0.8)
        del right["universe"]["0"]
        outcome = lift(left,right,"full")
        self.assertEqual(outcome["censored"],1)
        self.assertAlmostEqual(outcome["excess"],-0.2)
        self.assertEqual(lift(left,None,"full")["excess"],-1)

    def test_input_time(self):
        with self.assertRaises(ValueError):
            check(point(),START-1)
        self.assertIsNone(check(point()|{"filters":{}},START))
        self.assertTrue(check(point(),START))

    def test_never_open_early(self):
        with patch("apex.forward.as_of") as fetch, patch("time.time_ns",return_value=END*1000000-1):
            self.assertEqual(review(Mock())["status"],"pending")
            fetch.assert_not_called()

    def test_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Storage(Path(tmp),Policy(reserve_mib=1))
            with patch("apex.forward.as_of",return_value=None) as fetch, patch("time.time_ns",return_value=END*1000000):
                first = review(Mock(storage=storage))
                self.assertFalse(first["activation"])
                self.assertEqual(first,review(Mock(storage=storage)))
                self.assertEqual(fetch.call_count,COUNT+1)
                self.assertFalse(first["screens"]["full"]["further_study"])
