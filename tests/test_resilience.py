import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from apex.guard import Intent
from apex.market import DAY, MINUTE, PAIRS
from apex.paper import step
from apex.storage import Storage, Policy, LowSpace

T = 20000*DAY


class Resilience(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.storage = Storage(Path(tmp.name), Policy(reserve_mib=1))
        self.path = self.storage.data / "paper.sqlite"

    def tick(self, t=T, price=100, vol=0.001):
        quote = dict(observed_ms=t,bid=price,ask=price*1.0001,bid_qty=5000,ask_qty=5000)
        snapshot = dict(complete=True,cutoff_ms=t,
                        pairs={p:dict(complete=True,quote=quote) for p in PAIRS})
        intents = {p:Intent("test",0.99,0) for p in PAIRS}
        return step(self.storage,snapshot,intents,dict.fromkeys(PAIRS,vol),t+1,10000)

    def test_terminated_writer(self):
        self.tick()
        child = """import os,sqlite3,sys
from pathlib import Path
from apex.storage import Storage, Policy
store = Storage(Path(sys.argv[1]),Policy())
with store.writer():
    db = sqlite3.connect(store.data/'paper.sqlite')
    db.execute("UPDATE cycles SET state='corrupted'")
    os._exit(77)
"""
        result = subprocess.run([sys.executable,"-c",child,str(self.storage.root)],timeout=10)
        self.assertEqual(result.returncode,77)
        with self.storage.writer() as recovered:
            self.assertTrue(recovered)
            self.assertTrue(self.tick()["duplicate"])
        self.assertEqual(self.tick(T+MINUTE)["equity"],10000)

    def test_missing_database(self):
        self.tick()
        self.path.rename(self.path.with_suffix(".backup"))
        with self.assertRaises(ValueError):
            self.tick(T+MINUTE)
        self.assertFalse(self.path.exists())

    def test_atomic_tail_and_interrupted_marker(self):
        from scripts.verify_results import check_ledger
        self.tick()
        with patch("apex.paper.publish",side_effect=OSError()), self.assertRaises(OSError):
            self.tick(T+MINUTE)
        self.assertTrue(self.tick(T+MINUTE)["duplicate"])
        marker = json.loads((self.storage.data/"paper-head.json").read_text())
        self.assertEqual(marker["cutoff"],T+MINUTE)
        self.tick(T+2*MINUTE)
        self.assertEqual(check_ledger(self.path),3)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("UPDATE cycles SET audit=audit||' ' WHERE t=?", (T+2*MINUTE,))
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            self.tick(T+3*MINUTE)
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            check_ledger(self.path)

    def test_legacy_cash_migration_and_risk_corruption(self):
        from scripts.verify_results import check_ledger
        self.tick()
        marker = self.storage.data/"paper-head.json"
        marker.write_text(json.dumps(dict(initial=10000,cutoff=T)))
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("DROP TABLE fingerprints")
            db.execute("UPDATE cycles SET state=json_remove(state,'$.integrity_version')")
        self.assertEqual(check_ledger(self.path),1)
        self.tick(T+MINUTE)
        self.assertEqual(check_ledger(self.path),2)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("UPDATE cycles SET state=json_set(state,'$.day_open',8000) WHERE t=?", (T,))
        with self.assertRaisesRegex(ValueError,"policy"):
            check_ledger(self.path)

    def test_deleted_fingerprints(self):
        self.tick()
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("DELETE FROM fingerprints")
        with self.assertRaisesRegex(ValueError,"fingerprints"):
            self.tick(T+MINUTE)
        (self.storage.data/"paper-head.json").unlink()
        with self.assertRaisesRegex(ValueError,"fingerprints"):
            self.tick(T+MINUTE)

    @patch("apex.guard.APPROVED", frozenset({"test"}))
    def test_audit_rejects_even_balanced_fills_under_cash_policy(self):
        from scripts.verify_results import check_ledger
        self.assertEqual(self.tick()["positions"],2)
        with self.assertRaisesRegex(ValueError,"policy"):
            check_ledger(self.path)

    def test_semantic_corruption(self):
        self.tick()
        with closing(sqlite3.connect(self.path)) as db, db:
            row = json.loads(db.execute("SELECT state FROM cycles").fetchone()[0])
            row["cutoff"] += MINUTE
            db.execute("UPDATE cycles SET state=?", (json.dumps(row),))
        with self.assertRaises(ValueError):
            self.tick(T+MINUTE)

    def test_resource_failure(self):
        self.tick()
        for error in (MemoryError(),LowSpace(),sqlite3.OperationalError()):
            with patch("apex.paper.apply",side_effect=error),self.assertRaises(type(error)):
                self.tick(T+MINUTE)
        self.assertNotIn("duplicate",self.tick(T+MINUTE))

    @patch("apex.guard.APPROVED", frozenset({"test"}))
    def test_flash_and_false_signal(self):
        self.assertEqual(self.tick(vol=2)["positions"],0)
        self.assertEqual(self.tick(T+MINUTE)["positions"],2)
        self.assertEqual(self.tick(T+2*MINUTE,10)["positions"],0)
        for n in range(3,50):
            self.assertEqual(self.tick(T+n*MINUTE)["positions"],0)
