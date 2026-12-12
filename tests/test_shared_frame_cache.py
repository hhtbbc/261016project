import unittest

from astropy.time import Time
from astropy.utils import iers
import numpy as np

from atmosphere.density_interface import ConstantDensityDemo
from orbit.drag import DragForce, DragProperties, EarthFixedFrame
from orbit.frames import configure_time_data
from orbit.shared_frame_cache import SharedEarthFixedFrame
from orbit.spherical_harmonics_gravity import GcrsSphericalHarmonicsForce


class FrameCacheTests(unittest.TestCase):
    def setUp(self):
        self.table, _ = configure_time_data()
        self.frame = EarthFixedFrame(Time('2026-06-23T04:35:02', scale='utc'))
        self.r = np.array([6800000., -20000., 163000.])
        self.v = np.array([100., 7300., 2000.])
        self.cache = SharedEarthFixedFrame(self.frame)

    def test_exact_transform_and_cache(self):
        plain = self.frame.state_to_itrs(10., self.r, self.v)
        cached = self.cache.state_to_itrs(10., self.r, self.v)
        self.assertIs(self.cache.state_to_itrs(10., self.r.copy(), self.v.copy()), cached)
        self.assertEqual(cached[0], plain[0])
        for reference, result in zip(plain[1:], cached[1:]):
            np.testing.assert_array_equal(reference, result)
            self.assertFalse(result.flags.writeable)
        self.assertEqual(self.cache.stats()['cache_hits'], 1)
        self.assertEqual(self.cache.stats()['transform_calls'], 1)

    def test_one_bit_change_misses(self):
        for axis in range(3):
            with self.subTest(axis=axis):
                cache = SharedEarthFixedFrame(self.frame)
                t, r, v = 10., self.r.copy(), self.v.copy()
                cache.state_to_itrs(t, r, v)
                if axis == 0:
                    t = np.nextafter(t, np.inf)
                elif axis == 1:
                    r[0] = np.nextafter(r[0], np.inf)
                else:
                    v[0] = np.nextafter(v[0], np.inf)
                cache.state_to_itrs(t, r, v)
                self.assertEqual(cache.stats()['transform_calls'], 2)

    def test_nonfinite_rejected(self):
        for inputs in [(np.nan, self.r, self.v), (0., np.full(3, np.inf), self.v),
                       (0., self.r, np.full(3, np.nan))]:
            with self.assertRaisesRegex(ValueError, 'finite'):
                self.cache.state_to_itrs(*inputs)
        self.assertEqual(self.cache.stats()['total_calls'], 0)

    def test_eop_identity_change(self):
        self.cache.state_to_itrs(10., self.r, self.v)
        with iers.earth_orientation_table.set(self.table.copy()):
            self.cache.state_to_itrs(10., self.r, self.v)
        self.assertEqual(self.cache.stats()['transform_calls'], 2)

    def test_gravity_drag_use_one_full_transform(self):
        class CentralGravity:
            def acceleration_itrs(self, p):
                return -3.986e14*p/np.linalg.norm(p)**3

        gravity = GcrsSphericalHarmonicsForce(self.frame.epoch, CentralGravity())
        drag = DragForce(self.frame, ConstantDensityDemo(1e-12), DragProperties(400, 1, 2.2, 'test'))
        state = (10., self.r, self.v)
        independent = gravity(*state) + drag(*state)
        gravity.frame = drag.frame = self.cache
        np.testing.assert_array_equal(gravity(*state) + drag(*state), independent)
        self.assertEqual(self.cache.stats()['transform_calls'], 1)
