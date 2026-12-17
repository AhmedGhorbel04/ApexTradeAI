import unittest
from unittest.mock import Mock

from apex.__main__ import cadence, wait_cycle


class ScheduleTests(unittest.TestCase):
    def test_ordinary_and_late_cycles(self):
        self.assertAlmostEqual(cadence(56.2,58.0),17)
        self.assertAlmostEqual(cadence(3,4),71)
        self.assertEqual(cadence(15,90),45)
        self.assertEqual(cadence(15,195),60)
        self.assertEqual(cadence(15,73),62)
        self.assertEqual(cadence(300,5),60)

    def test_no_drift_under_late_wakeups(self):
        t = 56.7
        occupied = set()
        for n in range(1440):
            occupied.add(int(t//60))
            finish = t+2+n%13
            t = finish+cadence(t,finish)+0.65
        self.assertEqual(len(occupied),1440)
        self.assertAlmostEqual(t,1440*60+15.65)

    def test_interrupt_and_fractional_remainder(self):
        stop,done = Mock(),Mock()
        stop.exists.return_value = False
        done.wait.return_value = False
        wait_cycle(stop,done,1.5,clock=Mock(side_effect=[0,0,1,1.5]))
        self.assertEqual([c.args[0] for c in done.wait.call_args_list],[1,0.5])
        done.wait.reset_mock()
        done.wait.return_value = True
        wait_cycle(stop,done,60)
        done.wait.assert_called_once()
        done.wait.reset_mock()
        stop.exists.return_value = True
        wait_cycle(stop,done,60)
        done.wait.assert_not_called()
