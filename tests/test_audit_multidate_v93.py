from unittest import TestCase, main

import numpy as np

from audit_multidate_v93 import density_stats, window_mask, candidate, EX, OUT, read, load, digest, ROOT


class V93Audit(TestCase):
    def test_windows_make_nonoverlapping_partition(self):
        hours = np.array([0, .5, 1, 1.1, 3, 3.01, 6])
        masks = [window_mask(hours,b) for b in [(0,1),(1,3),(3,6)]]
        np.testing.assert_array_equal(np.sum(masks,axis=0),[0,1,1,1,1,1,1])
        self.assertTrue(window_mask(hours,(None,6)).all())

    def test_metrics_on_hand_computable_data(self):
        r = density_stats(np.array([1.,4.]),np.array([2.,2.]))
        self.assertAlmostEqual(r['RMSE'],np.sqrt(2.5))
        self.assertAlmostEqual(r['relative_RMS'],np.sqrt(.625))
        self.assertAlmostEqual(r['log_RMS'],np.log(2))
        self.assertAlmostEqual(r['MAE'],1.5)
        self.assertAlmostEqual(r['bias'],.5)
        self.assertAlmostEqual(r['relative_P95'],.975)

    def test_candidate_date_denylist_before_io(self):
        for day in ['2021-06-21','2022-06-21','2023-09-23','2023-01-04']:
            with self.assertRaisesRegex(ValueError,'allowlist'):
                candidate(day,[])

    def test_real_candidate_admission_and_hashes(self):
        rows = read(EX/'candidate_windows.csv')
        self.assertEqual(len(rows),3)
        for r in rows:
            self.assertEqual(r['admission'],'BLOCKED')
            self.assertEqual(r['effective_density_samples'],'NOT_EVALUATED')
            self.assertEqual(r['history_flag0'],r['evaluation_flag0'])
            self.assertEqual(r['history_flag0'],'720')
            self.assertEqual(digest(ROOT/r['SP3']),r['SP3_SHA256'])

    def test_actual_counts_and_reversal(self):
        check = load(EX/'independent_verification.json')
        self.assertEqual((check['density_rows'],check['orbit_rows'],check['state_tracks']),(120,60,10))
        rows = {(r['date'],r['pair']):r for r in read(OUT/'calibration_effects.csv') if r['window']=='prefix_6h'}
        for pair in ('C→D','E→F'):
            self.assertLess(float(rows['2023-01-04',pair]['orbit_RMS_improvement_pct']),0)
            self.assertGreater(float(rows['2023-03-24',pair]['orbit_RMS_improvement_pct']),0)


if __name__=='__main__':
    main(verbosity=2)
