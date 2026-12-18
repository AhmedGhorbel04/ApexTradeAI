import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apex.storage import Storage,Policy,LowSpace,MIB


class DiskTests(unittest.TestCase):
    def test_fresh_recursive_scan_and_veto(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Storage(root,Policy(reserve_mib=1))
            path = root/".cache/tmp/more/bytes"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"1234")
            (store.data/"extra").write_bytes(b"x")
            self.assertEqual(store.measure()["used"],5)
            path.write_bytes(b"1234567")
            self.assertEqual(store.measure()["used"],8)
            with (store.data/"extra").open("ab") as handle:
                handle.write(b"more")
                handle.flush()
                self.assertEqual(store.measure()["used"],12)
            with patch("apex.storage.shutil.disk_usage") as free:
                free.return_value.free = MIB
                with self.assertRaises(LowSpace):
                    store.admit()
            with patch("apex.storage.os.scandir",side_effect=PermissionError):
                with self.assertRaises(PermissionError):
                    store.admit()

    def test_nested_link_is_never_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Storage(root,Policy(reserve_mib=1))
            outside = root/"separate"
            outside.mkdir()
            try:
                (store.data/"link").symlink_to(outside,target_is_directory=True)
            except OSError:
                self.skipTest("Local account cannot create symbolic links")
            with self.assertRaises(ValueError):
                store.measure()
