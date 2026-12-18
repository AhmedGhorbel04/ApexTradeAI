import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.archive import digest
from apex.readiness import report, training
from apex.storage import Policy, Storage

NOW = 20001*86400+3600


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name).resolve(),Policy(reserve_mib=1))
        self.data = self.store.data
        self.anchor = self.data/"monitor-start.json"
        self.anchor.write_text("20001")

    def test_independent_lanes(self):
        info = report(self.store,NOW)
        self.assertFalse(info["reliability"]["passed"])
        self.assertEqual(info["reliability"]["error"],"FileNotFoundError")
        self.assertFalse(info["training_data"]["sufficient"])
        self.assertNotIn("error",info["training_data"])

    def test_maturity_requires_every_partition(self):
        self.assertFalse(training(self.store,20031)["sufficient"])
        with patch("apex.readiness.History.day",return_value=range(1440)) as mock:
            self.assertFalse(training(self.store,20030)["sufficient"])
            self.assertTrue(training(self.store,20031)["sufficient"])
            mock.side_effect = [range(1440)]*59+[range(1439)]
            self.assertFalse(training(self.store,20031)["sufficient"])

    def test_recheck_all_conditions(self):
        checks = dict(A=6,B=8,D=4,paper_cycles=1600)
        receipt = dict(created=NOW-2000)
        worker = dict(status="healthy")
        uptime = dict(passed=True,latest_minute=NOW//60)
        latest = dict(observed=NOW,errors={},checks=checks,backup=digest(receipt),
                      verified_window=True,uptime=uptime)
        folder = self.store.root/"reports/operations"
        folder.mkdir(parents=True)
        for name,obj in (
            ("observer",dict(time=NOW,checks=checks,errors={})),
            ("status",dict(started=NOW,complete=True)),
            ("worker-health",dict(time=NOW,run=worker,observe=worker))):
            (self.data/(name+".json")).write_text(json.dumps(obj))
        path = folder/"latest.json"
        path.write_text(json.dumps(latest))
        with patch("apex.readiness.audit",return_value=checks), patch(
                "apex.readiness.assess",return_value=uptime),patch(
                "apex.readiness.verify_backup",return_value=receipt):
            def gate(t=NOW):
                return report(self.store,t)["reliability"]["passed"]
            self.assertTrue(gate())
            self.assertFalse(gate(NOW+90))
            self.assertFalse(gate(NOW-1))
            for changes in (dict(backup="bad"),dict(errors={"audit":"failed"}),
                            dict(observed=NOW-421),dict(verified_window=False)):
                path.write_text(json.dumps(dict(latest,**changes)))
                self.assertFalse(gate())
            path.write_text(json.dumps(latest))
            (self.data/"STOP-OBSERVER").touch()
            self.assertFalse(gate())
