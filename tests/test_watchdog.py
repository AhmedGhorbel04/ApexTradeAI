import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from apex.storage import Policy,Storage
from apex.watchdog import arm,tick


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Storage(Path(tmp.name),Policy(reserve_mib=1))
        self.spawn = Mock(return_value=Mock(pid=22))

    def test_stop_and_veto(self):
        for name in ("STOP","STOP-OBSERVER"):
            (self.s.data/name).touch()
        tick(self.s,100,self.spawn)
        (self.s.data/"STOP").unlink()
        (self.s.data/"HALT").touch()
        tick(self.s,200,self.spawn)
        self.spawn.assert_not_called()

    def test_explicit_handoff(self):
        stop = self.s.data/"STOP"
        journal = self.s.data/"supervise-run.json"
        stop.touch()
        journal.write_text('[{"event":"retry_limit"}]')
        with self.assertRaises(ValueError):
            arm(self.s,"run")
        journal.write_text('[{"event":"stopped","code":0}]')
        halt = self.s.data/"HALT"
        halt.touch()
        with self.assertRaises(ValueError):
            arm(self.s,"run")
        self.assertTrue(stop.exists())
        halt.unlink()
        arm(self.s,"run")
        self.assertFalse(stop.exists())
        self.assertEqual(tick(self.s,100,self.spawn)["run"]["status"],"launching")
        with self.assertRaises(ValueError):
            arm(self.s,"run")

    def test_occupied_stale_and_retry(self):
        with self.s.lock("writer"),self.s.lock("watch-observe"):
            (self.s.data/"observer.json").write_text('{"time":998}')
            r = tick(self.s,1000,self.spawn)
            self.assertEqual(r["run"]["status"],"stale")
            self.assertEqual(r["observe"]["status"],"healthy")
            self.spawn.assert_not_called()
        for now in (1010,1040,1120,1230,1340):
            r = tick(self.s,now,self.spawn)
        self.assertEqual(self.spawn.call_count,6)
        self.assertEqual(r["run"]["status"],"rate_limited")

    def test_blocked_independent(self):
        file = self.s.data/"supervise-run.json"
        file.write_text(json.dumps([dict(event="retry_limit")]))
        r = tick(self.s,100,self.spawn)
        self.assertEqual(r["run"]["status"],"review_required")
        self.spawn.assert_called_once_with(self.s,"observe")
        file.write_text("malformed")
        self.assertEqual(tick(self.s,120,self.spawn)["run"]["status"],"blocked")
