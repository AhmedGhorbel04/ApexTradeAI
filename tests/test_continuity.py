import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

import ccxt

from apex.continuity import changes, database, gaps, scheduled, status, worker_alerts
from apex.forecast import save
from apex.market import Spot
from apex.research_queue import BOOKS, folder, tick
from apex.storage import Storage, Policy
from apex.watchdog import serve, tick as monitor


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name), Policy(reserve_mib=1))

    def test_ledger_recovery_and_idempotence(self):
        with closing(sqlite3.connect(self.store.data/"paper.sqlite")) as db, db:
            db.execute("CREATE TABLE cycles(t INTEGER PRIMARY KEY)")
            db.executemany("INSERT INTO cycles VALUES(?)",[(60000,),(225*60000,),(226*60000,)])
        self.assertEqual(gaps(self.store)[0]["missing"],223)
        for t in (20000,20900):
            scheduled(self.store,lambda *_:"waiting",lambda:t)
        with closing(sqlite3.connect(database(self.store))) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE source='ledger'").fetchone(),(1,))
        self.assertTrue(status(self.store,21000)["healthy"])
        self.assertFalse(status(self.store,23000)["healthy"])

    def test_clock_quarantine_and_recovery(self):
        call = Mock(return_value="waiting")
        for t in (21000,14000,16000,21900):
            scheduled(self.store,call,lambda:t)
        self.assertEqual(call.call_count,2)
        old = dict(time=1,monotonic=1,pid=1)
        new = dict(time=14764,monotonic=31,pid=1)
        self.assertEqual([e["kind"] for e in changes(old,new,90)],
                         ["heartbeat_gap","clock_discontinuity"])
        (self.store.data/"worker-health.json").write_text(json.dumps(old))
        spawn = Mock()
        self.assertEqual(monitor(self.store,0,spawn)["run"]["status"],"clock_regression")
        spawn.assert_not_called()

    def test_interrupted_and_failed_tick(self):
        path = self.store.data/"research-health.json"
        path.write_text(json.dumps(dict(time=100,pid=-1,status="running")))
        with self.assertRaises(RuntimeError):
            scheduled(self.store,Mock(side_effect=RuntimeError("sensitive")),lambda:200)
        self.assertFalse(status(self.store,201)["healthy"])
        self.assertNotIn("sensitive",path.read_text())
        with closing(sqlite3.connect(database(self.store))) as db:
            kinds = [json.loads(row[0])["kind"] for row in db.execute("SELECT detail FROM events")]
        self.assertEqual(kinds,["worker_alerts","interrupted","failed"])

    def test_independent_stale_and_recovery_alerts(self):
        def heartbeat(t):
            for name,record in (("worker-health",dict(time=t,run=dict(status="healthy"),
                                                      observe=dict(status="healthy"))),
                               ("observer",dict(time=t,errors={})),
                               ("status",dict(started=t,cutoff_ms=t*1000,complete=True))):
                (self.store.data/(name+".json")).write_text(json.dumps(record))
        heartbeat(1200)
        self.assertEqual(worker_alerts(self.store,1201),[])
        self.assertEqual(worker_alerts(self.store,1300),["watchdog_stale_or_future"])
        with patch("apex.continuity.time.monotonic",return_value=1000):
            scheduled(self.store,lambda *_:"waiting",lambda:1800)
        self.assertIn("observer_stale_or_future",status(self.store,1801)["worker_alerts"])
        heartbeat(2700)
        with patch("apex.continuity.time.monotonic",return_value=1900):
            scheduled(self.store,lambda *_:"waiting",lambda:2700)
        self.assertEqual(status(self.store,2701)["worker_alerts"],[])
        with closing(sqlite3.connect(database(self.store))) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE source='scheduler'").fetchone(),(2,))

    @patch("apex.research_queue.available",return_value=2**31)
    def test_week_waits_for_closed_clock(self,available):
        due = BOOKS["Q2-1"]
        root = folder(self.store)
        root.mkdir(parents=True)
        save(root/"state.json",dict(completed=[],errors={},attempts={}))
        with patch("apex.research_queue.order",return_value=["Q2-1"]),patch(
                "apex.research_queue.compute",return_value={"approved":False}) as compute:
            for stamp in (due-60000,due+60000):
                (self.store.data/"status.json").write_text(json.dumps(dict(complete=True,cutoff_ms=stamp)))
                self.assertEqual(tick(self.store,due),"awaiting_clock")
            compute.assert_not_called()
            self.assertEqual(tick(self.store,due+60000),"Q2-1")

    def test_retry_survives_restart(self):
        method = Mock(side_effect=ccxt.RateLimitExceeded())
        with patch("time.time",return_value=100):
            api = Spot(self.store)
            api._exchange.last_response_headers = {"Retry-After":"621"}
            with self.assertRaises(ccxt.RateLimitExceeded):
                api._get(method,{})
        with patch("time.time",return_value=720),self.assertRaises(ccxt.RateLimitExceeded):
            Spot(self.store)._get(method,{})
        self.assertEqual(method.call_count,1)
        with patch("time.time",return_value=722):
            self.assertEqual(Spot(self.store)._get(lambda _:"ok",{}),"ok")

    def test_transient_service_failure_bounded(self):
        with patch("apex.watchdog.Storage",return_value=self.store),patch(
                "apex.watchdog.tick",side_effect=PermissionError),patch(
                "apex.watchdog.time.sleep") as sleep,self.assertRaises(PermissionError):
            serve()
        self.assertEqual([c.args[0] for c in sleep.call_args_list],[5,10])
