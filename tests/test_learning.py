import unittest
from apex.learning import alarm, detector_check, due


class LearningTests(unittest.TestCase):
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
