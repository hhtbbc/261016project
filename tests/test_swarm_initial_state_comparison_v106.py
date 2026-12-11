"""Analytic checks of the circular sensitivity and velocity convention."""
import unittest

import numpy as np

from orbit.hill_initial_state import hill_initial_transition


class HillTests(unittest.TestCase):
    def test_origin_and_semigroup(self):
        n = .0011
        np.testing.assert_array_equal(hill_initial_transition(0,n),np.eye(6))
        np.testing.assert_allclose(hill_initial_transition(1240,n),
            hill_initial_transition(1200,n)@hill_initial_transition(40,n),atol=3e-12)

    def test_position_derivative_in_rotating_frame(self):
        s = np.array([40.,80.,-2.,.12,-.08,.32])
        n = .0011
        delta = hill_initial_transition(900,n)@s
        actual = ((hill_initial_transition(900.01,n)-hill_initial_transition(899.99,n))@s)[:3]/.02
        np.testing.assert_allclose(actual,delta[3:]-np.cross([0,0,n],delta[:3]),atol=2e-9)

    def test_transverse_velocity_couples_to_along_phase(self):
        n=.0011
        full_period=2*np.pi/n
        velocity=np.array([0.,0.,0.,0.,.1,0.])
        delta=hill_initial_transition(full_period,n)@velocity
        self.assertAlmostEqual(delta[1],-3*full_period*.1,places=9)
