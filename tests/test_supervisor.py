import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch

from apex.storage import Policy,Storage
from apex.supervisor import supervise


class SupervisionTests(unittest.TestCase):
    @patch.dict("os.environ", {"APEX_AUTOMATIC":"1"})
    def test_automatic_launch_preserves_stop(self):
        stop = self.s.data/"STOP"
        stop.touch()
        launch = Mock()
        self.assertEqual(supervise(self.s,"run",self.done,launch),1)
        launch.assert_not_called()
        self.assertTrue(stop.exists())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Storage(Path(tmp.name),Policy(reserve_mib=1))
        self.done = Mock()
        self.done.is_set.return_value = False
        self.done.wait.return_value = False
        self.journal = self.s.data/"supervise-run.json"

    @staticmethod
    def child(code):
        p = Mock(returncode=code)
        p.poll.return_value = code
        return p

    def test_bounded_restart(self):
        launch = Mock(return_value=self.child(77))
        self.assertEqual(supervise(self.s,"run",self.done,launch),1)
        self.assertEqual(launch.call_count,4)
        self.assertEqual(self.done.wait.call_count,370)
        self.assertEqual(json.loads(self.journal.read_text())[-1]["event"],"retry_limit")

    def test_interrupt_backoff(self):
        launch = Mock(return_value=self.child(77))
        self.done.wait.side_effect = lambda delay:(self.s.data/"STOP").touch()
        self.assertEqual(supervise(self.s,"run",self.done,launch),0)
        launch.assert_called_once()
        self.assertTrue((self.s.data/"STOP").exists())

    def test_halt_and_lost_ledger(self):
        halt = self.s.data/"HALT"
        halt.touch()
        launch = Mock()
        self.assertEqual(supervise(self.s,"run",self.done,launch),1)
        self.assertTrue(halt.exists())
        halt.unlink()
        (self.s.data/"paper-head.json").write_text("{}")
        self.assertEqual(supervise(self.s,"run",self.done,launch),1)
        launch.assert_not_called()

    def test_real_exit_then_success(self):
        statuses = iter((77,0))
        def launch(store,role):
            child = subprocess.Popen([sys.executable,"-c","import sys;sys.exit(int(sys.argv[1]))",
                                      str(next(statuses))],cwd=store.root)
            child.wait(timeout=10)
            return child
        self.assertEqual(supervise(self.s,"run",self.done,launch),0)
        self.assertEqual(self.done.wait.call_count,10)

    def test_crash_corrupts_database(self):
        def launch(store,role):
            (store.data/"paper.sqlite").write_bytes(b"corrupt")
            return self.child(1)
        self.assertEqual(supervise(self.s,"run",self.done,launch),1)
        self.assertEqual(json.loads(self.journal.read_text())[-1]["event"],"blocked")

    def test_lock_does_not_clear_stop(self):
        stop = self.s.data/"STOP-OBSERVER"
        stop.touch()
        with self.s.lock("maintenance"),self.assertRaises(OSError):
            supervise(self.s,"observe",Event())
        self.assertTrue(stop.exists())

    def test_signal_during_run(self):
        child = self.child(None)
        child.wait.side_effect = lambda:setattr(child,"returncode",0)
        self.done.wait.return_value = True
        self.assertEqual(supervise(self.s,"observe",self.done,Mock(return_value=child)),0)
        child.wait.assert_called_once()
        self.assertTrue((self.s.data/"STOP-OBSERVER").exists())
        self.assertFalse((self.s.data/"STOP").exists())
