import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from apex.soak import record
from apex.storage import Policy, Storage


class SoakTests(unittest.TestCase):
    @patch("apex.soak.WINDOW",5)
    def test_gaps_and_repeats(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Storage(Path(tmp),Policy(reserve_mib=1))
            def cycle(minute, cutoff):
                return record(storage,dict(started=minute*60, cutoff_ms=cutoff*60000,
                                           complete=True,paper={}))
            self.assertFalse(cycle(1,1)["passed"])
            self.assertFalse(cycle(5,1)["passed"])
            self.assertEqual(cycle(5,1)["cycles"],2)
            for n in range(6,11):
                last = cycle(n,n)
            self.assertTrue(last["passed"])
            (storage.data/"HALT").touch()
            self.assertFalse(cycle(11,11)["passed"])
