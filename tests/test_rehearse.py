import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.archive import MODEL_START,HOUR
from apex.rehearse import rehearse
from apex.storage import Storage, Policy


class RehearsalTests(unittest.TestCase):
    def test_train_prefix_and_sealed_restart(self):
        rows = [(MODEL_START+i*HOUR,100,102,98,100+i%2,1000) for i in range(260*24)]
        seen = []
        def fit(data,peer):
            self.assertEqual(len(data),720)
            self.assertEqual(data,peer)
            seen.append(data[-1][0])
            return {"version":len(seen)}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Storage(root,Policy(reserve_mib=1))
            args = store,rows,rows,0,root,"synthetic"
            with patch("apex.rehearse.train",side_effect=fit),patch(
                    "apex.rehearse.estimate",return_value={"base":0.5,"p_up":0.51}):
                score = rehearse(*args)
                self.assertEqual(seen,[MODEL_START+(day*24-1)*HOUR for day in range(30,260,14)])
                self.assertEqual(score["n"],690)
                self.assertFalse(score["approved"])
                self.assertEqual(rehearse(*args),score)
                self.assertEqual(len(seen),17)
                with self.assertRaises(ValueError):
                    rehearse(*args[:-1],"other source")
