"""Directed tests for the independently configured gravity kernel."""
import hashlib
import unittest

import numpy as np

from orbit.gravity_high_degree import HighDegreeEarthGravity, read_egm2008_prefix
from orbit.spherical_harmonics_gravity import GM, SphericalHarmonicsGravity
from prepare_high_degree_gravity_v105 import RAW


class HighDegreeGravityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = RAW/'gravity_high_degree.so'
        if not cls.library.is_file():
            raise unittest.SkipTest('Compile the project-local high-degree kernel first')

    def test_coefficients_require_matching_digest(self):
        path = next(RAW.glob('EGM2008_DEG*_PREFIX.gfc'))
        with self.assertRaisesRegex(ValueError, 'SHA'):
            read_egm2008_prefix(path,'0'*64)
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        coefficients=read_egm2008_prefix(path,digest)
        self.assertEqual(coefficients[0,0],(1.,0.))
        self.assertEqual(coefficients[1,1],(0.,0.))

    def test_monopole_and_potential_sign(self):
        model=HighDegreeEarthGravity(0,0,{(0,0):(1.,0.)},self.library)
        p=np.array([4.e6,-3.e6,5.e6])
        u,a=model.evaluate_itrs(p)
        radius=np.linalg.norm(p)
        np.testing.assert_allclose(u,-GM/radius,rtol=1e-14)
        np.testing.assert_allclose(a,-GM*p/radius**3,rtol=1e-14)

    def test_independent_order_selection_and_poles(self):
        legacy=SphericalHarmonicsGravity(8,3)
        model=HighDegreeEarthGravity(8,3,legacy.coefficients,self.library)
        with self.assertRaises(ValueError):
            HighDegreeEarthGravity(8,9,legacy.coefficients,self.library)
        for p in ([4e6,3e6,-5e6],[0.,0.,6850000.],[0.,0.,-6850000.]):
            u,a=model.evaluate_itrs(p)
            u0,a0=legacy.evaluate_itrs(p)
            np.testing.assert_allclose(u,u0,rtol=1e-14)
            np.testing.assert_allclose(a,a0,rtol=1e-14,atol=1e-14)
        with self.assertRaises(ValueError):
            model.evaluate_itrs([0.,0.,0.])

    def test_acceleration_matches_potential_directional_gradient(self):
        path=next(RAW.glob('EGM2008_DEG*_PREFIX.gfc'))
        coefficients=read_egm2008_prefix(path,hashlib.sha256(path.read_bytes()).hexdigest())
        degree=max(n for n,_ in coefficients)
        model=HighDegreeEarthGravity(degree,degree,coefficients,self.library)
        p=np.array([4.5e6,2e6,4.8e6])
        u=np.array([2.,-3.,1.])/np.sqrt(14)
        h=64.
        values=[model.potential_itrs(p+i*h*u) for i in (-2,-1,1,2)]
        directional_gradient=(values[0]-8*values[1]+8*values[2]-values[3])/(12*h)
        np.testing.assert_allclose(directional_gradient,-u@model.acceleration_itrs(p),rtol=1e-8,atol=1e-8)
