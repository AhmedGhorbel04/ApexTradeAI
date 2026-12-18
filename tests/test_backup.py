import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from apex.recovery import backup,verify
from apex.storage import Policy, Storage,LowSpace
from apex.paper import initial
from apex.registry import registry
from apex.soak import record


class BackupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.s = Storage(self.root,Policy(reserve_mib=1))
        state = initial(10000)
        state["cutoff"]=60000
        with closing(sqlite3.connect(self.s.data/"paper.sqlite")) as db,db:
            db.execute("CREATE TABLE cycles(t,state,audit)")
            db.execute("INSERT INTO cycles VALUES(60000,?,'{}')",(json.dumps(state),))
        with registry(self.s):
            pass
        record(self.s,dict(started=60,cutoff_ms=60000,complete=True,paper={}))

    def test_atomic_and_corrupt(self):
        result = backup(self.s,86400)
        self.assertEqual(result,backup(self.s,86500))
        path = self.root/"checkpoints/safety/utc-1"
        (path/"paper.sqlite").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            verify(path)
        with self.assertRaises(ValueError):
            backup(self.s,86501)
        self.assertEqual(backup(self.s,172800)["databases"]["paper.sqlite"]["rows"],1)

    def test_retention(self):
        for day in range(1,5):
            backup(self.s,day*86400)
        folder = self.root/"checkpoints/safety"
        self.assertFalse((folder/"utc-1").exists())
        (folder/"utc-2/important").touch()
        backup(self.s,5*86400)
        self.assertTrue((folder/"utc-2/important").exists())

    def test_resource_limit(self):
        self.s.policy=Policy(budget_mib=1)
        with self.assertRaises(LowSpace):
            backup(self.s,86400)

    def test_failures_persist_without_exception_messages(self):
        for _ in range(2):
            record(self.s,dict(started=120,complete=False,error="TimeoutError",paper_error="raw details"))
        with closing(sqlite3.connect(self.s.data/"health.sqlite")) as db:
            self.assertEqual(db.execute("SELECT * FROM failures ORDER BY stage").fetchall(),
                             [(2,"error","TimeoutError"),(2,"paper_error","unknown")])
        self.assertTrue(backup(self.s,86400))

    def test_concurrent_snapshot_rejected(self):
        with self.s.lock("backup"), self.assertRaises(OSError):
            backup(self.s,86400)
        with self.s.writer("run"):
            self.assertTrue(backup(self.s,86400))

    def test_row_count_cannot_prove_redundancy(self):
        backup(self.s,86400)
        with closing(sqlite3.connect(self.s.data/"health.sqlite")) as db,db:
            db.execute("UPDATE health SET alerts='[\"changed\"]'")
        for day in range(2,6):
            backup(self.s,day*86400)
        folder = self.root/"checkpoints/safety"
        self.assertEqual(verify(folder/"utc-1")["created"],86400)
        self.assertFalse((folder/"utc-2").exists())
