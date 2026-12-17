import tempfile
import unittest
from pathlib import Path

from apex.registry import observe, register, registry
from apex.storage import Storage, Policy


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name), Policy(reserve_mib=1))
        self.proof = dict(independent=True, all_folds=True, adjusted_p=0.01, stress_net=0.02,
                          excess=0.01, drawdown=0.02, brier_gain=0.001)

    def test_rejected(self):
        with registry(self.store) as db:
            bad = self.proof | {"independent":False}
            self.assertEqual(register(db, "bad", bad), "rejected")
            self.assertEqual(register(db, "bad", bad), "rejected")
            with self.assertRaises(ValueError):
                register(db, "bad", self.proof)
            with self.assertRaises(ValueError):
                observe(db, "bad", 1, 0, 0, 0, 0)

    def test_shadow_and_rollback(self):
        with registry(self.store) as db:
            self.assertEqual(register(db, "test", self.proof), "shadow")
            for day in range(30):
                observe(db, "test", day, 0.001, 0, 0.2, 0.25)
            self.assertEqual(db.execute("SELECT id FROM models WHERE status='champion'").fetchone()[0], "test")
        with registry(self.store) as db:
            with self.assertRaises(ValueError):
                observe(db, "test", 29, 0, 0, 0, 0)
            observe(db, "test", 30, -0.02, 0, 0.3, 0.25)
            self.assertEqual(db.execute("SELECT id FROM models WHERE status='champion'").fetchone()[0], "cash")
            self.assertEqual(db.execute("SELECT count(*) FROM transitions").fetchone()[0], 6)
