import unittest
import numpy as np

from apex.recurrent import gradients, initialize, predict, windows


class RecurrentTests(unittest.TestCase):
    def test_every_gradient_by_central_difference(self):
        seq = np.random.default_rng(42).normal(size=(3, 4, 2))
        y = np.array([[0, 0.4], [1, -1.0], [1, 0.2]])
        for kind in ("lstm", "gru"):
            params = initialize(kind, 2, units=2)
            loss, deriv = gradients(kind, params, seq, y)
            self.assertGreater(loss, 0)
            for w, dw in zip(params, deriv, strict=True):
                for ix in np.ndindex(w.shape):
                    old = w[ix]
                    w[ix] = old+1e-5
                    plus = gradients(kind, params, seq, y)[0]
                    w[ix] = old-1e-5
                    minus = gradients(kind, params, seq, y)[0]
                    w[ix] = old
                    self.assertAlmostEqual(dw[ix], (plus-minus)/2e-5, places=7)

    def test_future_values_cannot_change_earlier_outputs(self):
        x = np.random.default_rng(42).normal(size=(50, 3))
        y = np.column_stack((x[:, 0]>0, x[:, 1]))
        np.testing.assert_array_equal(windows(x)[10], x[3:11])
        for name in ("lstm", "gru"):
            first = predict(name, x, y, x)
            perturbed = x.copy()
            perturbed[25:] *= 100
            second = predict(name, x, y, perturbed)
            np.testing.assert_array_equal(first[:25], second[:25])
            self.assertTrue(np.all((first[:, 0]>=0)&(first[:, 0]<=1)))
            self.assertTrue(np.isfinite(first).all())
