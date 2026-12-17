import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.history import History
from apex.market import DAY, MINUTE, PAIRS
from apex.storage import Storage, Policy


class CacheTests(unittest.TestCase):
    def test_skip_and_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = History(Storage(Path(tmp),Policy(reserve_mib=1)))
            try:
                pair = PAIRS[0]
                rows = {t:(t,100,100,100,100,5) for t in range(DAY,DAY*2,MINUTE)}
                h.write(pair,1,rows)
                h.sync(None,pair,DAY*2)
                with patch.object(h,"day",wraps=h.day) as checked:
                    self.assertEqual(h.sync(None,pair,DAY*2),(0,True))
                    checked.assert_not_called()
                    del rows[DAY]
                    h.write(pair,1,rows)
                    class Feed:
                        @staticmethod
                        def candles(pair,start,stop):
                            return [(start,100,100,100,100,5)]
                    self.assertEqual(h.sync(Feed(),pair,DAY*2),(1,True))
                    checked.assert_called_once()
            finally:
                h.db.close()
