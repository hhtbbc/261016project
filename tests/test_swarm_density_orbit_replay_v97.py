"""Independent analytic checks, no propagation or external data acquisition."""
import unittest

import numpy as np

from analyze_swarm_density_orbit_replay_v97 import hill_response, integrate_vector, score_identity, slope


class AttributionTests(unittest.TestCase):
    def test_constant_force_vector_integral(self):
        t=np.array([0.,2.,3.,10.])
        a=np.tile([1.,2.,3.],(len(t),1))
        v,r=integrate_vector(t,a)
        np.testing.assert_allclose(v,t[:,None]*a)
        np.testing.assert_allclose(r,.5*t[:,None]**2*a)

    def test_hill_constant_along_force_analytic(self):
        n=.0011
        t=np.linspace(0,3600,1801)
        a=2e-8
        vector=np.tile([0.,a,0.],(len(t),1))
        r,v=hill_response(t,vector,n)
        # Integrate Kx=2(1−cos nt)/n and Ky=(4 sin nt−3nt)/n independently.
        expected_x=2*a/n*(t-np.sin(n*t)/n)
        expected_y=a*(4*(1-np.cos(n*t))/n**2-1.5*t**2)
        np.testing.assert_allclose(r[:,0],expected_x,rtol=0,atol=1e-6)
        np.testing.assert_allclose(r[:,1],expected_y,rtol=0,atol=1e-6)
        np.testing.assert_allclose(v[:,1],a*(4*np.sin(n*t)/n-3*t)+n*expected_x,atol=1e-8)

    def test_cross_term_can_reverse_benefit(self):
        a=np.array([[0.,1.,0.]])
        d=np.array([[0.,-.25,0.]])
        _,negative,quadratic,improved=score_identity(a,d)
        _,positive,_,worse=score_identity(-a,d)
        self.assertEqual((negative,positive,quadratic),(-.5,.5,.0625))
        self.assertLess(improved,1.)
        self.assertGreater(worse,1.)

    def test_slope_has_intercept_and_correct_sign(self):
        t=np.array([0.,1.,2.])
        self.assertAlmostEqual(slope(t,5.-2*t),-2.)


if __name__=='__main__':
    unittest.main(verbosity=2)
