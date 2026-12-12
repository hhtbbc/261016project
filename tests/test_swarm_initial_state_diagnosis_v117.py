import unittest

from astropy.time import Time
import numpy as np
from sgp4.api import Satrec, WGS72

from analyze_swarm_initial_state_comparison_v106 import initial_error
from orbit.frames import gps_calendar_to_time
from run_swarm_initial_state_diagnosis_v117 import (
    V116, compare_teme, core, independent_tle_epoch, state_elements, teme_and_gcrs, v112,
)


class InitialDiagnosisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.configure_time_data()
        cls.cfg = core.read_json(V116/'20260721/config.json')
        cls.lines = cls.cfg['TLE']['lines']
        cls.tle = v112.parse_tle(*cls.lines)
        cls.t0 = Time('2026-07-21T06:00:02', scale='utc')

    def test_satellite_identity_with_valid_checksum(self):
        malformed = []
        for line in self.lines:
            prefix = line[:2]+'39453'+line[7:68]
            checksum = sum(int(c) if c.isdigit() else int(c=='-') for c in prefix)%10
            malformed.append(prefix+str(checksum))
        with self.assertRaisesRegex(ValueError, 'Unexpected satellite'):
            v112.parse_tle(*malformed)

    def test_reject_wrong_checksum(self):
        a, b = self.lines
        with self.assertRaisesRegex(ValueError, 'checksum'):
            v112.parse_tle(a[:-1]+str((int(a[-1])+1)%10), b)

    def test_time_anchors(self):
        self.assertLess(abs((independent_tle_epoch(self.lines[0])-self.tle.epoch).sec), 1e-8)
        recovered = gps_calendar_to_time(['2026-07-21T06:00:20'])
        self.assertLess(abs((recovered[0]-self.t0).sec), 1e-7)

    def test_SGP4_split_UTC_and_tsince(self):
        teme, gcrs = teme_and_gcrs(self.tle, self.t0)
        rec = Satrec.twoline2rv(*self.lines,WGS72)
        minutes = ((self.t0.jd1-rec.jdsatepoch)+(self.t0.jd2-rec.jdsatepochF))*1440.
        code, r, v = rec.sgp4_tsince(minutes)
        self.assertEqual(code, 0)
        np.testing.assert_array_equal(teme[0], 1000*np.r_[r, v])
        np.testing.assert_array_equal(gcrs[0], self.cfg['GCRS_si'])

    def test_explicit_frame_and_round_trip(self):
        teme, gcrs = teme_and_gcrs(self.tle, self.t0)
        explicit = compare_teme(teme[0,:3], teme[0,3:], self.t0)
        np.testing.assert_allclose(explicit, gcrs[0], atol=1e-6, rtol=0)
        p,v = core.transform_state(gcrs[:,:3], gcrs[:,3:], Time([self.t0]), 'GCRS', 'TEME')
        np.testing.assert_allclose(np.column_stack((p,v)), teme, atol=1e-6, rtol=0)

    def test_residual_decomposition_and_osculating_energy(self):
        ref = np.array([6800000., 0., 0., 0., 7650., 0.])
        estimate = ref+np.array([1., 2., 3., -4., 5., 6.])
        row = initial_error('sample', 'test', estimate, ref)
        self.assertEqual([row[k] for k in ('R_m','A_m','C_m','vR_m_s','vA_m_s','vC_m_s')],
                         [1.,2.,3.,-4.,5.,6.])
        self.assertAlmostEqual(row['position_m'], np.sqrt(14))
        self.assertAlmostEqual(row['velocity_m_s'], np.sqrt(77))
        # Incline both states with an orthogonal rotation. The energy difference is invariant.
        inclined = np.array([[1.,0.,0.], [0.,.6,-.8], [0.,.8,.6]])
        r_state, e_state = [(x.reshape(2,3)@inclined).ravel() for x in (ref, estimate)]
        self.assertAlmostEqual(row['energy_delta_m2_s2'],
                               state_elements(e_state)['energy_m2_s2']-state_elements(r_state)['energy_m2_s2'])
