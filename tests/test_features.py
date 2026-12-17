import unittest

from apex.archive import START, HOUR
from apex.features import features, NAMES


class CausalTests(unittest.TestCase):
    def test_prefix(self):
        rows = [(START+i*HOUR, 100+i, 101+i, 99+i, 100+i, 1000) for i in range(80)]
        before = features(rows, rows, 60)
        self.assertEqual(before, features(rows[:61], rows[:61], 60))
        changed = rows[:61]+[(0, 0, 0, 0, 0, 0)]*19
        self.assertEqual(before, features(changed, changed, 60))
        self.assertEqual(before[1], "bull")
        self.assertEqual(len(before[0]), len(NAMES))
        with self.assertRaises(ValueError):
            features(rows, rows[1:], 60)

    def test_thin(self):
        rows = [(START+i*HOUR, 100, 100, 100, 100, 0) for i in range(50)]
        self.assertEqual(features(rows, rows, 49)[1], "thin")
