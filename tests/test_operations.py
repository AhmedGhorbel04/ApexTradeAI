import os
import sys
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.__main__ import main
from apex.storage import Storage, Policy
from scripts.benchmark_disk import prior
from scripts.benchmark_sync import benchmark


class OperationsTests(unittest.TestCase):
    def test_real_commands_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            for command in ("halt","stop","stop-observer"):
                with patch("apex.__main__.Storage",return_value=store),patch(
                        "sys.argv",["apex",command]),patch("builtins.print"):
                    self.assertEqual(main(),0)
            self.assertEqual({p.name for p in store.data.iterdir()},
                             {"HALT","STOP","STOP-JOB","STOP-OBSERVER"})

    def test_task_launcher_routes_to_watchdog(self):
        root = Path(__file__).resolve().parents[1]
        with patch.dict(os.environ),patch.object(sys,"path",list(sys.path)),patch(
                "apex.watchdog.serve") as serve,patch("os.chdir") as chdir:
            runpy.run_path(str(root/"scripts/worker_service.py"),run_name="__main__")
            chdir.assert_called_once_with(root)
            serve.assert_called_once_with()
            self.assertEqual(os.environ["OMP_NUM_THREADS"],"1")

    def test_sync_and_disk_controls(self):
        self.assertEqual(benchmark(days=2)["rows"],2880)
        with tempfile.TemporaryDirectory() as tmp:
            store = Storage(Path(tmp),Policy(reserve_mib=1))
            (store.data/"sample").write_bytes(b"check")
            self.assertEqual(prior(store.root),store.measure()["used"])
