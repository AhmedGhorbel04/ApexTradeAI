import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import ccxt

from apex.history import History
from apex.market import DAY, MINUTE, PAIRS, Quote, Spot, candle, symbol
from apex.storage import LowSpace, Policy, Storage

PAIR = PAIRS[0]
END = 20000 * DAY


class Feed:
    def candles(self, pair, start, stop):
        return [(t, 10, 13, 8, 11, 2) for t in reversed(range(start, stop, MINUTE))]


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = Storage(self.root, Policy(history_minutes=10, reserve_mib=1))
        self.h = History(self.store)
        self.addCleanup(self.h.db.close)
        self.feed = Feed()

    def test_idempotence_and_rollover(self):
        for end, count in [(END, 10), (END, 0), (END + MINUTE, 1)]:
            self.assertEqual(self.h.sync(self.feed, PAIR, end), (count, True))
        self.assertEqual(len(self.h.bars(PAIR, END - DAY, END + MINUTE)), 11)

    def test_complete_buckets_only_and_prefix(self):
        self.h.sync(self.feed, PAIR, END)
        start = END - 10 * MINUTE
        before = self.h.bars(PAIR, start, END - MINUTE, 5)
        self.assertEqual(before, [(start, 10, 13, 8, 11, 10)])
        self.h.sync(self.feed, PAIR, END + MINUTE)
        self.assertEqual(self.h.bars(PAIR, start, END - MINUTE, 5), before)
        self.assertEqual(self.h.bars(PAIR, start, END, 15), [])

    def test_full_day(self):
        self.store.policy = Policy(history_minutes=1440, reserve_mib=1)
        self.h.sync(self.feed, PAIR, END)
        for minutes in (1, 5, 15, 60, 240, 1440):
            self.assertEqual(len(self.h.bars(PAIR, END - DAY, END, minutes)), 1440 // minutes)

    def test_repair_interior_gap(self):
        self.h.sync(self.feed, PAIR, END)
        day = END // DAY - 1
        rows = self.h.day(PAIR, day)
        del rows[END - 4 * MINUTE]
        self.h.write(PAIR, day, rows)
        self.assertEqual(self.h.sync(self.feed, PAIR, END), (1, True))

    def test_crash_during_publish(self):
        self.h.sync(self.feed, PAIR, END)
        replace = os.replace

        def crash(src, dest):
            if dest.suffix == ".parquet":
                raise OSError
            replace(src, dest)

        with patch("os.replace", side_effect=crash), self.assertRaises(OSError):
            self.h.sync(self.feed, PAIR, END + MINUTE)
        self.assertEqual(len(self.h.bars(PAIR, END - DAY, END + MINUTE)), 10)
        self.assertEqual(self.h.sync(self.feed, PAIR, END + MINUTE), (1, True))

    def test_duplicate_conflict_missing_and_future(self):
        rows = self.feed.candles(PAIR, END - 10 * MINUTE, END)
        for invalid in (rows[1:], rows + [(END, 10, 13, 8, 11, 2)],
                        rows + [(rows[0][0], 10, 13, 8, 12, 2)]):
            with self.assertRaises(ValueError):
                self.h.sync(Mock(candles=Mock(return_value=invalid)), PAIR, END)
        self.assertEqual(self.h.sync(Mock(candles=Mock(return_value=rows + rows)), PAIR, END), (10, True))

    def test_budget_resume(self):
        self.store.policy = Policy(history_minutes=600, pages_per_cycle=1, reserve_mib=1)
        self.assertEqual(self.h.sync(self.feed, PAIR, END), (500, False))
        self.assertEqual(self.h.sync(self.feed, PAIR, END), (100, True))

    def test_storage_veto(self):
        self.store.policy = Policy(budget_mib=1)
        with self.assertRaises(LowSpace):
            self.h.sync(self.feed, PAIR, END)
        self.assertEqual(list(self.store.data.iterdir()), [])

    def test_lock_and_crash_marker(self):
        with self.assertRaises(InterruptedError), self.store.writer():
            with self.assertRaises(OSError), self.store.writer():
                self.fail("Concurrent writer")
            raise InterruptedError
        with self.store.writer() as recovered:
            self.assertTrue(recovered)
        with self.store.writer() as recovered:
            self.assertFalse(recovered)

    def test_retention(self):
        folder = self.root / "checkpoints/rolling"
        folder.mkdir(parents=True)
        for n in range(6):
            (folder / f"step-{n:012d}.ckpt").touch()
        (folder / "approved.ckpt").touch()
        self.store.maintain()
        self.assertEqual(len(list(folder.iterdir())), 4)
        self.assertTrue((folder / "approved.ckpt").exists())


class PublicTests(unittest.TestCase):
    def test_validation(self):
        for i, bad in enumerate((1, 0, 9, -1, float("nan"), float("inf"))):
            row = [END, 10, 13, 8, 11, 2]
            row[i] = bad
            with self.assertRaises(ValueError):
                candle(row)
        with self.assertRaises(ValueError):
            symbol("../USD")
        with self.assertRaises(ValueError):
            Quote(END, 10, 9, 1, 2)

    def test_clock(self):
        api = Spot()
        with patch.object(api, "_get", return_value={"serverTime": END + 1}):
            with patch("time.time", return_value=END / 1000):
                self.assertEqual(api.cutoff(), END - MINUTE)
            with patch("time.time", return_value=END / 1000 + 20), self.assertRaises(ValueError):
                api.cutoff()

    def test_retry(self):
        method = Mock(side_effect=[ccxt.RequestTimeout(), ccxt.ExchangeNotAvailable(), "ok"])
        with patch("time.sleep") as sleep:
            self.assertEqual(Spot()._get(method, {}), "ok")
            self.assertEqual(sleep.call_count, 2)

    def test_rate_limit(self):
        method = Mock(side_effect=ccxt.RateLimitExceeded())
        api = Spot()
        for _ in range(2):
            with self.assertRaises(ccxt.RateLimitExceeded):
                api._get(method, {})
        self.assertEqual(method.call_count, 1)

    def test_http_date_persists_on_reconnect(self):
        from email.utils import formatdate
        with tempfile.TemporaryDirectory() as tmp,patch("time.time",return_value=1700000000):
            storage = Storage(Path(tmp),Policy(reserve_mib=1))
            method = Mock(side_effect=ccxt.RateLimitExceeded())
            api = Spot(storage)
            api._exchange.last_response_headers = {"retry-after":formatdate(1700000600,usegmt=True)}
            with self.assertRaises(ccxt.RateLimitExceeded):
                api._get(method,{})
            self.assertEqual(float((storage.data/"spot-retry-until").read_text()),1700000600)
            with self.assertRaises(ccxt.RateLimitExceeded):
                Spot(storage)._get(method,{})
            method.assert_called_once()
