import tempfile
import unittest
from pathlib import Path

from apex.history import History
from apex.market import DAY
from apex.storage import Policy,Storage
from apex.universe import archive,as_of


class PointHistory(unittest.TestCase):
    def test_midnight(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            h = History(store)
            try:
                previous = dict(observed_ms=DAY-1000,universe={"TESTUSDT":{}})
                archive(store,previous)
                archive(store,previous)
                archive(store,dict(observed_ms=DAY+1000,universe={}))
                self.assertEqual(as_of(h,DAY),previous)
                self.assertIsNone(as_of(h,DAY-1100))
                self.assertIsNone(as_of(h,DAY+400000))
                with self.assertRaises(ValueError):
                    archive(store,dict(observed_ms=DAY-1000,universe={}))
            finally:
                h.db.close()
