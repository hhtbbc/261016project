import unittest

import numpy as np

from diagnose_swarm_mainline_v120 import decompose, diagnose


class MainlineDiagnosis(unittest.TestCase):
    def test_signed_axes_and_norm(self):
        truth = np.array([7e6, 0, 0, 0, 7500, 0])
        delta = np.array([-3, 4, 0, 1, 2, 3])
        result = decompose(truth + delta, truth)
        self.assertEqual(result['position_RAC_m'], [-3, 4, 0])
        self.assertEqual(result['velocity_RAC_m_s'], [1, 2, 3])
        self.assertEqual(result['position_norm_m'], 5)
        self.assertAlmostEqual(result['squared_position_share_along'], 0.64)
        self.assertEqual(decompose(truth, truth)['position_norm_m'], 0)

    def test_frozen_input_and_exact_utc_reproduction(self):
        rows = diagnose()['windows']
        self.assertAlmostEqual(rows['20260721']['position_norm_m'], 14042.2958905, places=5)
        self.assertAlmostEqual(rows['20260707']['position_norm_m'], 499.59934618, places=5)
        for d in rows.values():
            self.assertTrue(d['EOP_UT1_IERS_B'])
            self.assertLess(abs(d['reference_epoch_difference_s']), 1e-7)
            self.assertLess(d['independent_TEME_chain_position_m'], 1e-6)
            self.assertEqual(d['GPS_minus_UTC_s'], 18)
            self.assertFalse(d['native_interpolation'])
            self.assertEqual(d['physical_cause'], 'UNKNOWN')
