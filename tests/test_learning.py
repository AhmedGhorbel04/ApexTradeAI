import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from apex.archive import HOUR, MODEL_START
from apex.learning import advance, alarm, detector_check, due
from apex.storage import Storage, Policy


class LearningTests(unittest.TestCase):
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
