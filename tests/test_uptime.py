import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from scripts.check_uptime import assess


class UptimeTests(unittest.TestCase):
    def test_uncommitted_and_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root/"data"
            folder.mkdir()
            (folder/"running.json").write_text('{"command":"run"}')
            with closing(sqlite3.connect(folder/"health.sqlite")) as db, db:
                db.execute("CREATE TABLE health(minute INTEGER PRIMARY KEY,cutoff,ok,alerts,halted)")
                db.executemany("INSERT INTO health VALUES(?,?,1,'[]',0)",
                               [(i,60000*i) for i in range(1,1441)])
            with closing(sqlite3.connect(folder/"paper.sqlite")) as db, db:
                db.execute("CREATE TABLE cycles(t INTEGER PRIMARY KEY)")
                db.executemany("INSERT INTO cycles VALUES(?)",[(60000*i,) for i in range(1,1440)])
            self.assertFalse(assess(root,86400)["passed"])
            with closing(sqlite3.connect(folder/"paper.sqlite")) as db, db:
                db.execute("INSERT INTO cycles VALUES(?)",(60000*1440,))
            self.assertTrue(assess(root,86400)["passed"])
            self.assertFalse(assess(root,87000)["passed"])
            (folder/"HALT").touch()
            self.assertFalse(assess(root,86400)["passed"])
