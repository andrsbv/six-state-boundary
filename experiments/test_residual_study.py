import unittest

import numpy as np

from residuals.optics import bell_states, check, projectors


class OpticalReference(unittest.TestCase):
    def test_observed_settings(self):
        self.assertEqual(check()[0], 17 * 2 * 4)

    def test_matched_axis_control(self):
        # Uniform predictions on every axis would fail this control.
        phi_plus = next(bell_states())
        for setting, expected in (("XX", [.5, 0, 0, .5]),
                                  ("YY", [0, .5, .5, 0]),
                                  ("ZZ", [.5, 0, 0, .5])):
            p = np.trace(projectors(setting) @ phi_plus, axis1=1, axis2=2)
            np.testing.assert_allclose(p, expected, atol=1e-15, rtol=0)
