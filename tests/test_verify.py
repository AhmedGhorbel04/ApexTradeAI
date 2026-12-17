import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from apex.history import History
from apex.market import DAY, MINUTE, PAIRS
from apex.storage import Policy, Storage
from apex.verify import verify


class ReferenceTests(unittest.TestCase):
    def test_verify_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp), Policy(reserve_mib=1))
            history = History(store)
            end = DAY * 20000
            source = Mock()
            source.cutoff.return_value = end + MINUTE
            source.candles.side_effect = lambda p, a, b: [
                (t, 10, 12, 9, 11, 2) for t in range(a, b, MINUTE)]
            source.reference.side_effect = lambda p, t, m: (t, 10, 12, 9, 11, 2*m)
            try:
                (store.data / "development.json").write_text(json.dumps({"stop": end}))
                self.assertEqual(verify(history, source)["pairs"][PAIRS[0]]["inserted"], 1441)
                self.assertEqual(verify(history, source)["pairs"][PAIRS[1]]["inserted"], 0)
                source.reference.side_effect = lambda p, t, m: (t, 10, 12, 9, 11, 3*m)
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    verify(history, source)
            finally:
                history.db.close()
