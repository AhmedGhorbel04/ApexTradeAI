import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from apex.observer import inspect
from apex.storage import Policy,Storage


class ObserverTests(unittest.TestCase):
    def test_failure_never_marks_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            storage = Storage(root,Policy(reserve_mib=1))
            report = root/"reports/operations/first-window.json"
            with patch("apex.observer.backup",return_value={}), patch(
                    "apex.observer.assess",return_value={"passed":True}), patch(
                    "apex.observer.verify_results",side_effect=[ValueError(),{},{}]):
                self.assertFalse(inspect(storage,lambda:86400)["verified_window"])
                self.assertFalse(report.exists())
                self.assertTrue(inspect(storage,lambda:86401)["verified_window"])
                inspect(storage,lambda:86402)
                self.assertEqual(json.loads(report.read_text())["observed"],86401)

    def test_concurrent_observers(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Storage(Path(tmp),Policy(reserve_mib=1))
            with storage.lock("maintenance"),self.assertRaises(OSError):
                with storage.lock("maintenance"):
                    self.fail("Concurrent maintenance lock")
