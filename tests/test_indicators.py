import unittest

from apex.archive import HOUR, MODEL_START
from apex.indicators import stream


def rows(step):
    return [(MODEL_START+i*HOUR,*([100+step*i]*4),100) for i in range(100)]


class Indicators(unittest.TestCase):
    def test_flat(self):
        self.assertEqual(list(stream(rows(0))),[(0,0,0,0,0)]*52)

    def test_monotone(self):
        for sign in (1,-1):
            x = list(stream(rows(sign)))
            self.assertAlmostEqual(x[0][4],1)
            self.assertGreater(x[0][0]*sign,0)
            self.assertAlmostEqual(x[0][2],sign*9.5/(2*33.25**0.5))
            self.assertGreater(x[0][3],0)

    def test_prefix_and_gaps(self):
        data = rows(1)
        self.assertEqual(list(stream(data[:70])),list(stream(data))[:22])
        with self.assertRaises(ValueError):
            list(stream(data[:62]+data[63:]))
