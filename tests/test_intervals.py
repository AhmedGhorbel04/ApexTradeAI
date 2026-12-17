import unittest
from apex.uncertainty import radius


class IntervalTests(unittest.TestCase):
    def test_rank(self):
        self.assertEqual(radius(list(range(100))),90)
        with self.assertRaises(ValueError):
            radius([0.1]*30)
        with self.assertRaises(ValueError):
            radius([float("nan")]*50)
