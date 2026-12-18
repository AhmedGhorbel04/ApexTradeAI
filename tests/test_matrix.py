import tempfile
import unittest
from pathlib import Path

from scripts.check_matrix import audit,static_check


class MatrixTests(unittest.TestCase):
    def test_placeholders(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"unfinished.py"
            for body in ("...", "pass", "raise NotImplementedError()", "'doc only'"):
                path.write_text("def pending(): "+body)
                with self.assertRaises(ValueError):
                    static_check(path)

    def test_inventory_and_scopes(self):
        report = audit()
        self.assertEqual(report["sections"],40)
        self.assertEqual(report["aode"],13)
        self.assertGreater(report["requirements"],140)

    def test_approval_and_unsafe_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"guard.py"
            for change in ("APPROVED = {'research'}","import council","venue.create_order()"):
                path.write_text("APPROVED=frozenset()\n"+change)
                with self.assertRaises(ValueError):
                    static_check(path)
