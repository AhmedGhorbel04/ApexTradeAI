import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from apex.guard import Intent
from apex.market import DAY, MINUTE, PAIRS
from apex.paper import step
from apex.storage import Policy, Storage

T = 20000*DAY


class PaperTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Storage(Path(tmp.name), Policy(reserve_mib=1))
        self.path = self.s.data / "paper.sqlite"
        self.intent = {p:Intent("fixture", 0.8, 0.1) for p in PAIRS}
        self.vol = dict.fromkeys(PAIRS, 0.001)

    def call(self, t=T, price=100, age=1000, ask=0.01, qty=1000):
        quote = dict(observed_ms=t, bid=price, ask=price+ask, bid_qty=qty, ask_qty=qty)
        snap = dict(complete=True, cutoff_ms=t,
                    pairs={p:dict(complete=True, quote=quote) for p in PAIRS})
        return step(self.s, snap, self.intent, self.vol, t+age, 10000)

    def last(self):
        with closing(sqlite3.connect(self.path)) as db:
            return json.loads(db.execute("SELECT state FROM cycles ORDER BY t DESC LIMIT 1").fetchone()[0])

    def test_veto(self):
        self.assertEqual(set(self.call()["decisions"].values()), {"unapproved"})
        with self.assertRaises(ValueError):
            self.call(T+MINUTE, age=16000)
        self.assertEqual(self.last()["cutoff"], T)

    def test_persistent_veto_receipts(self):
        from scripts.verify_results import check_ledger
        first = self.call()["execution"]
        for p in PAIRS:
            self.assertEqual(first[p]["status"],"vetoed")
            self.assertFalse(first[p]["pending"])
        self.intent = {}
        second = self.call(T+MINUTE)["execution"]
        self.assertEqual(second[PAIRS[0]]["status"],"no_action")
        self.assertEqual(check_ledger(self.path),2)

    @patch("apex.guard.APPROVED", frozenset({"fixture"}))
    def test_partial_exit_does_not_queue_a_fill(self):
        p = PAIRS[0]
        entry = self.call()["execution"][p]
        self.assertEqual(entry["status"],"entered")
        exit_order = self.call(T+MINUTE,97,qty=20)["execution"][p]
        self.assertEqual(exit_order["status"],"reduced")
        self.assertEqual(exit_order["time_in_force"],"IOC")
        self.assertFalse(exit_order["pending"])
        self.assertAlmostEqual(entry["remaining_units"]-exit_order["remaining_units"],1)
        (self.s.data/"HALT").touch()
        halted = self.call(T+2*MINUTE,97)["execution"][p]
        self.assertEqual(halted["status"],"vetoed")
        self.assertEqual(halted["remaining_units"],exit_order["remaining_units"])

    @patch("apex.guard.APPROVED", frozenset({"fixture"}))
    def test_hold_fees_and_stop(self):
        result = self.call()
        self.assertEqual(result["positions"], 2)
        state = self.last()
        self.assertLessEqual((state["equity"] - state["cash"])/state["equity"], 0.075)
        self.assertTrue(self.call()["duplicate"])
        self.assertEqual(state, self.last())
        self.assertEqual(self.call(T+MINUTE, 97)["positions"], 0)
        state = self.last()
        self.assertAlmostEqual(state["pnl"], state["realized"])
        self.assertGreater(state["fees"], 0)
        self.assertEqual(set(self.call(T+2*MINUTE)["decisions"].values()), {"cooldown"})
        with self.assertRaises(ValueError):
            self.call(T)

    @patch("apex.guard.APPROVED", frozenset({"fixture"}))
    def test_crash_and_loss(self):
        with patch("apex.paper.apply", side_effect=[None, OSError()]), self.assertRaises(OSError):
            self.call()
        self.assertEqual(self.call()["positions"], 2)
        self.assertEqual(self.call(T+MINUTE, 20)["positions"], 0)
        self.assertTrue(self.last()["drawdown_stop"])
        self.assertTrue(self.last()["daily_stop"])
        self.assertEqual(self.call(T+DAY)["positions"], 0)

    @patch("apex.guard.APPROVED", frozenset({"fixture"}))
    def test_manual_halt_and_liquidity(self):
        marker = self.s.data / "HALT"
        marker.touch()
        self.assertEqual(set(self.call()["decisions"].values()), {"halt"})
        self.assertEqual(self.call(T+MINUTE)["positions"], 0)
        marker.unlink()
        self.assertEqual(self.call(T+2*MINUTE, ask=0.20)["positions"], 0)
        self.assertEqual(self.call(T+3*MINUTE, qty=1)["positions"], 0)
        self.intent = {p:Intent("fixture", 0.5, 0.3) for p in PAIRS}
        self.assertEqual(self.call(T+4*MINUTE)["positions"], 0)

    @patch("apex.guard.APPROVED", frozenset({"fixture"}))
    def test_volatility(self):
        self.vol = dict.fromkeys(PAIRS, 0.03)
        self.call()
        self.assertLess(10000 - self.last()["cash"], 100)

    def test_unknown_or_invalid_input_never_commits(self):
        self.intent["unexpected"] = Intent()
        with self.assertRaises(ValueError):
            self.call()
        self.intent.clear()
        self.vol[PAIRS[0]] = True
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse(self.path.exists())

    @patch("apex.guard.APPROVED",frozenset({"fixture"}))
    def test_marked_realized_and_halted_display(self):
        from apex.dashboard import ledger
        self.call()
        (self.s.data/"HALT").touch()
        self.call(T+MINUTE,90)
        state,_,_,_ = ledger(self.s)
        self.assertEqual(state["realized"],0)
        self.assertLess(state["marked_open_pnl"],0)
        self.assertTrue(all(e["reason"]=="halt" for e in state["decisions"].values()))
        (self.s.data/"HALT").unlink()
        self.call(T+2*MINUTE,90)
        state,_,_,_ = ledger(self.s)
        self.assertEqual(state["positions"],{})
        self.assertAlmostEqual(state["marked_open_pnl"],0)
        self.assertLess(state["realized"],0)
