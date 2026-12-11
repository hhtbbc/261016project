"""V113 checks of bounded history, one-factor wrapper and cohort semantics."""
import unittest

import numpy as np

from run_swarm_density_initial_increment_v113 import ScaledDensity, fit_window, T0


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.start='2026-06-21T01:33:02Z'
        self.utc=np.datetime64('2026-06-21T01:33:00')+np.arange(363)*np.timedelta64(30,'s')

    def fit(self,observed):
        return fit_window(self.utc,observed,np.ones(363),np.ones(363,bool),calibration_start=self.start,
                          cutoff=T0,minimum_count=288,minimum_span_s=6000)

    def test_poisoned_outside_window_leaves_fit_and_mask_identical(self):
        base=np.full(363,4.)
        one,mask=self.fit(base)
        poison=base.copy()
        poison[~mask]=np.nan
        two,mask2=self.fit(poison)
        self.assertEqual(one,two)
        np.testing.assert_array_equal(mask,mask2)
        self.assertEqual(one.sample_count,360)
        self.assertEqual(one.multiplier,2.)
        indices=np.flatnonzero(mask)
        self.assertEqual((indices[0],indices[-1]),(1,360))

    def test_exact_cutoff_excluded_and_low_coverage_rejected(self):
        shifted=self.utc.astype('datetime64[s]')+np.timedelta64(2,'s')
        base=np.full(363,4.)
        cal,mask=fit_window(shifted,base,np.ones(363),np.ones(363,bool),calibration_start=self.start,
                            cutoff=T0,minimum_count=288,minimum_span_s=6000)
        self.assertTrue(mask[0])
        self.assertFalse(mask[360])
        base[1:95]=0
        with self.assertRaisesRegex(ValueError,'Insufficient'):
            self.fit(base)

    def test_wrapper_queries_current_state_and_fails_on_invalid_result(self):
        class Model:
            def density_kg_m3(self,query):
                return query
        corrected=ScaledDensity(Model(),.5)
        self.assertEqual(corrected.density_kg_m3(2.),1.)
        self.assertEqual(corrected.density_kg_m3(4.),2.)
        with self.assertRaises(ValueError):
            corrected.density_kg_m3(float('nan'))
