import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from apex.archive import DAY, HOUR, START, backfill, read, validate
from apex.history import History
from apex.market import PAIRS
from apex.storage import Policy, Storage


class ArchiveTests(unittest.TestCase):
    def test_restart_and_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = History(Storage(Path(tmp), Policy(reserve_mib=1)))
            feed = Mock()
            feed.cutoff.return_value = START + 360*DAY
            feed.hourly.side_effect = lambda p, t, n: [(t+i*HOUR, 5, 7, 4, 6, 2) for i in range(n)]
            try:
                result = backfill(h, feed, Mock(side_effect=[False, True]), days=40)
                self.assertTrue(result["interrupted"])
                a = backfill(h, feed, lambda: False, days=40)
                self.assertEqual(a, backfill(h, feed, lambda: False, days=40))
                self.assertEqual(feed.hourly.call_count, 4)
                bars = read(h, PAIRS[0], 19, 25)
                self.assertEqual(len(bars), 144)
                self.assertEqual(bars[0][0], START+19*DAY)
                next((h.storage.data / "hourly").glob("BTC*.json")).write_text("[]")
                with self.assertRaisesRegex(ValueError, "checksum"):
                    read(h, PAIRS[0], 0, 40)
            finally:
                h.db.close()

    def test_gap(self):
        with self.assertRaises(ValueError):
            validate([(START, 1, 1, 1, 1, 1)] * 480, START)
