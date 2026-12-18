import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from apex.archive import HOUR, MODEL_START
from apex.learning import advance, alarm, detector_check, due
from apex.storage import Storage, Policy


class LearningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Storage(Path(tmp.name),Policy(reserve_mib=1))
        self.folder = self.store.root/"fit"
        self.rows = [(MODEL_START+i*HOUR,100,101,99,100,1000) for i in range(720)]

    def step(self):
        return advance(self.store,self.folder,30,[self.rows,self.rows],origin=MODEL_START)

    def test_resume_one_pair_and_check_evidence(self):
        with patch("apex.learning.train",side_effect=[{"btc":1},RuntimeError("private"),{"eth":2}]) as fit:
            with self.assertRaises(RuntimeError):
                self.step()
            self.assertNotIn("private",(self.folder/"fit-30.json").read_text())
            self.rows[0] = (*self.rows[0][:5],2000)
            with self.assertRaisesRegex(ValueError,"Changed fit inputs"):
                self.step()
            self.rows[0] = (*self.rows[0][:5],1000)
            self.assertEqual(self.step()["active"],"cash")
            self.assertEqual(fit.call_count,3)
            self.assertEqual(json.loads((self.folder/"model-30.json").read_text())["models"],
                             {"BTC/USDT":{"btc":1},"ETH/USDT":{"eth":2}})
            (self.folder/"model-30.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"Changed checkpoint"):
                self.step()

    def test_after_publish_before_head(self):
        from apex.storage import publish
        def interrupt(path,value):
            if path.name=="state.json":
                raise OSError("interrupted")
            publish(path,value)
        with patch("apex.learning.train",return_value={"fixture":1}) as fit:
            with patch("apex.learning.publish",side_effect=interrupt),self.assertRaises(OSError):
                self.step()
            self.assertEqual(self.step()["active"],"cash")
            self.assertEqual(fit.call_count,2)
            (self.folder/"state.json").unlink()
            (self.folder/"fit-30.json").unlink()
            with self.assertRaisesRegex(ValueError,"Missing fit receipt"):
                self.step()
            self.assertEqual(fit.call_count,2)

    def test_persistent_failure_budget(self):
        with patch("apex.learning.train",side_effect=RuntimeError) as fit:
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    self.step()
            with self.assertRaisesRegex(ValueError,"Review incomplete"):
                self.step()
            self.assertEqual(fit.call_count,2)

    def test_no_clock_rollback_or_silent_retraining(self):
        from apex.learning import checkpoint_state
        with patch("apex.learning.train",return_value={"fixture":1}):
            self.step()
        with self.assertRaisesRegex(ValueError,"clock"):
            checkpoint_state(self.folder,29)
        (self.folder/"state.json").unlink()
        with self.assertRaisesRegex(ValueError,"Missing training checkpoint"):
            checkpoint_state(self.folder,31)

    def test_enforce_alignment_before_training_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Storage(root,Policy(reserve_mib=1))
            rows = [(MODEL_START+i*HOUR,100,101,99,100,1000) for i in range(720)]
            folder = root/"fit"
            with patch("apex.learning.train",return_value={"dummy":1}) as fit:
                with self.assertRaises(ValueError):
                    advance(store,folder,30,[rows,rows[1:]+rows[-1:]],origin=MODEL_START)
                fit.assert_not_called()
                status = advance(store,folder,30,[rows,rows],origin=MODEL_START)
                self.assertEqual(status["active"],"cash")
                self.assertEqual(advance(store,folder,30,[rows,rows],origin=MODEL_START),status)
                self.assertEqual(fit.call_count,2)

    def test_cooldown(self):
        self.assertTrue(due(None,0,False))
        self.assertFalse(due(1,3,True))
        self.assertTrue(due(1,4,True))
        self.assertFalse(due(1,14,False))
        self.assertTrue(due(1,15,False))

    def test_alarm(self):
        self.assertFalse(alarm([0.1]*95+[1]))
        self.assertTrue(alarm([0.2]*72+[0.5]*24))
        self.assertLess(detector_check()["shift_delay"],24)
        with self.assertRaises(ValueError):
            alarm([float("nan")])

    def test_loss_history_bound_to_review(self):
        with patch("apex.learning.train",return_value={"fixture":1}):
            self.step()
        path = self.folder/"state.json"
        state = json.loads(path.read_text())
        state["errors"]["BTC/USDT"] = [.9]*96
        path.write_text(json.dumps(state))
        with self.assertRaisesRegex(ValueError,"Changed daily state"):
            self.step()
