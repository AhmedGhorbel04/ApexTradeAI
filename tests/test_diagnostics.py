import json
import tempfile
import unittest
from pathlib import Path

from apex.dashboard import load, snapshot
from apex.diagnostics import evidence, leaderboard
from apex.registry import registry
from apex.storage import Policy, Storage


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name), Policy(reserve_mib=1))

    def test_weekly_research_visibility(self):
        from apex.forecast import save
        from apex.research_queue import folder
        root = folder(self.store)
        root.mkdir(parents=True)
        save(root/"state.json",dict(checked=1000,completed=["W-1"],running=None,errors={},
                                    ready=["W-2"],next_due=3000))
        self.assertIn("Research queue unreadable",evidence(self.store,1,load,False)["research_alerts"])
        save(root/"W-1.json",dict(key="W-1",result=dict(approved=False,board=[],training_hours=0,
                                  test_hours=0,insufficient="training coverage")))
        q = evidence(self.store,1,load,False)["quant"]
        self.assertEqual(q["weekly"]["reason"],"training coverage")
        self.assertEqual(q["ready"],["W-2"])
        self.assertEqual(q["next_due"],3000)

    def test_queue_alerts_isolated_from_ledger(self):
        from apex.forecast import save
        from apex.research_queue import folder
        root = folder(self.store)
        root.mkdir(parents=True)
        path = root/"state.json"
        save(path,dict(checked=1000,completed=[],running=None,errors={}))
        info = evidence(self.store,1900,load,False)
        self.assertIn("Research scheduler stale",info["research_alerts"])
        self.assertEqual(info["quant"]["rows"],[])
        path.write_text("{}")
        self.assertIn("Research queue unreadable",evidence(self.store,1900,load,False)["research_alerts"])

    def test_rank_within_study(self):
        with registry(self.store) as db:
            for name,source,loss in (("B","study2",0.1),("C","study1",0.32),("A","study1",0.23)):
                raw = dict(source=source,zones={"BTC/USDT":{"bear":loss}})
                db.execute("INSERT INTO models VALUES(?,'rejected',?)",(name,json.dumps(raw)))
        board = leaderboard(self.store)
        self.assertEqual(len(board["groups"]),2)
        self.assertEqual(board["groups"][0]["scores"],[(0.23,"A"),(0.32,"C")])
        self.assertEqual(len(board["models"]),4)

    def test_freshness_and_stops(self):
        marker = self.store.data/"observer.json"
        report = self.store.root/"reports/operations/latest.json"
        report.parent.mkdir(parents=True)
        good = dict(observed=500,errors={},checks=dict(paper_cycles=1440),backup="digest",
                    verified_window=True,uptime=dict(passed=True))
        report.write_text(json.dumps(good))
        marker.write_text(json.dumps(dict(time=500,errors={})))
        self.assertFalse(evidence(self.store,510,load,True)["verified"])
        watchdog = self.store.data/"worker-health.json"
        for stamp in (400,520,500):
            watchdog.write_text(json.dumps(dict(time=stamp,run=dict(status="healthy"),
                                                observe=dict(status="healthy"))))
            self.assertEqual(evidence(self.store,510,load,True)["verified"],stamp==500)
        self.assertTrue(evidence(self.store,510,load,True)["verified"])
        good.update(forecast=dict(latest=dict(observed=510000,end=560000,research_only=True)),
                    trends=dict(latest=dict(observed_ms=510000)))
        good.update(shifts=dict(status="measured",end=510000))
        report.write_text(json.dumps(good))
        self.assertNotIn("forecast",evidence(self.store,509,load,True))
        self.assertIn("forecast",evidence(self.store,510,load,True))
        self.assertIn("shifts",evidence(self.store,510,load,True))
        self.assertNotIn("shifts",evidence(self.store,509,load,True))
        self.assertNotIn("forecast",evidence(self.store,560,load,True))
        self.assertIn("trends",evidence(self.store,560,load,True))
        for now,eligible in ((510,False),(900,True),(490,True)):
            self.assertFalse(evidence(self.store,now,load,eligible)["verified"])
        marker.write_text(json.dumps(dict(time=500,errors={"audit":"ValueError"})))
        self.assertFalse(evidence(self.store,510,load,True)["verified"])
        marker.write_text("bad")
        self.assertTrue(snapshot(self.store)[0]["evidence"]["errors"])

    def test_corrupt_registry_isolated(self):
        (self.store.data/"research.sqlite").write_bytes(b"not a database")
        info = snapshot(self.store)[0]["evidence"]
        self.assertFalse(info["verified"])
        self.assertIn("Research records unavailable",info["errors"])
