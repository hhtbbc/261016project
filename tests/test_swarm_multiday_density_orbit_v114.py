"""V114 window identity, calibration isolation and inherited cutoff checks."""
import unittest
from unittest.mock import patch

import numpy as np

from analyze_swarm_multiday_density_orbit_v114 import cohort_stats,load_old,summary
from run_swarm_multiday_density_orbit_v114 import DAYS,Window,calibration_for,core,frozen_config,pairs,sample_window


class MultidayTests(unittest.TestCase):
    def test_no_default_and_explicit_cutoff(self):
        with self.assertRaises(ValueError):
            Window('20260621')
        for day in DAYS:
            w=Window(day)
            cfg=dict(day=day,window=w.prereg)
            h,first,middle=sample_window(cfg,True)
            f,next_record,stop=sample_window(cfg,False)
            self.assertEqual((len(h),len(f)),(360,720))
            self.assertEqual(middle,next_record)
            self.assertEqual(stop-first,1080)
            cutoff=np.datetime64(cfg['window']['t0'][:19])
            self.assertTrue(np.all(h<cutoff))
            self.assertTrue(np.all(f>=cutoff))
            self.assertEqual(h[-1]+np.timedelta64(30,'s'),f[0])

    def test_cross_window_source_rejected_before_io(self):
        one,two=map(Window,DAYS)
        cfg=dict(day=two.day,window=two.prereg)
        with self.assertRaisesRegex(ValueError,'different windows'):
            pairs(one,cfg,history=True)

    def test_real_freezes_and_cross_window_calibration_rejection(self):
        one,two=map(Window,DAYS)
        if not (one.raw/'calibration_samples.npz').is_file() or not (two.raw/'calibration_samples.npz').is_file():
            self.skipTest('Local calibration samples not distributed')
        a,b=frozen_config(one),frozen_config(two)
        one_cal,two_cal=calibration_for(one,a),calibration_for(two,b)
        self.assertNotEqual(one_cal['multiplier'],two_cal['multiplier'])
        self.assertNotEqual(a['initial_sha256'],b['initial_sha256'])
        self.assertNotEqual(a['frozen_driver']['ap'],b['frozen_driver']['ap'])
        with patch.object(core,'read_json',return_value=two_cal):
            with self.assertRaisesRegex(ValueError,'does not match'):
                calibration_for(one,a)
        original=core.read_json
        def wrong_config(path):
            return dict(b) if path.name=='config.json' else original(path)
        with patch.object(core,'read_json',side_effect=wrong_config):
            with self.assertRaisesRegex(ValueError,'does not match'):
                frozen_config(one)
        with patch.object(core,'sha',return_value='f'*64):
            with self.assertRaisesRegex(ValueError,'does not match'):
                calibration_for(one,a)

    def test_cohorts_exclude_missing_windows_without_counting_them_as_losses(self):
        old=load_old()
        rows=summary({'20260621':old,'20260622':([],[],[],[],None,None)})
        checks=cohort_stats(rows)
        self.assertFalse(checks['new'].get('B4_vs_B0_RMS'))
        self.assertEqual(checks['all']['B4_vs_B0_RMS']['improved'],1)
        self.assertEqual(checks['all']['B0_vs_B3_terminal']['improved'],0)
