from unittest import TestCase

from astropy.time import Time
import numpy as np

from audit_swarm_3d_drivers_v101 import gpi_receipt, msis_receipt
from analyze_swarm_3d_density_orbit_v101 import cross_windows
import run_swarm_3d_density_orbit_v101 as run


class ReplicationTest(TestCase):
    def test_strict_prestart_tle_and_sp3_time(self):
        run.prior.configure_time_data()
        epoch=Time(run.T0,scale='utc')
        tle=run.v98.select_tle(run.read_archive(run.TLE),epoch)
        self.assertTrue(tle.epoch<epoch)
        self.assertEqual(tle.archive_id,281416)
        self.assertEqual(len(run.reference(epoch).times[::6]),361)

    def test_one_historical_record(self):
        data,identity=run.snapshot()
        self.assertEqual(data.record,16)
        self.assertEqual(data.epoch.isot,run.SNAPSHOT+'.000')
        self.assertEqual(set(identity),{'DEN','ZG'})
        self.assertEqual(set(data.cache),{'DEN','ZG'})
        self.assertTrue(np.isfinite(data.cache['DEN']).all())
        self.assertTrue((data.cache['DEN']>0).all())
        self.assertTrue((np.diff(data.cache['ZG'],axis=0)>0).all())

    def test_driver_frozen_but_retrospective(self):
        msis,s7=msis_receipt(),gpi_receipt()
        self.assertTrue(msis['frozen_all_21600_s'])
        self.assertFalse(msis['available_at_origin_verified'])
        self.assertFalse(s7['available_at_origin_verified'])
        self.assertEqual(s7['Kp_nodes'][1]['end_utc'],'2023-03-21T09:00:00Z')

    def test_reversal_signed(self):
        def row(m,rms):
            return dict(method=m,hours=6,date='test',RMS_m=rms,terminal_m=rms,
                        R_RMS_m=1,A_RMS_m=2,C_RMS_m=3,velocity_RMS_m_s=.1)
        prior=[row('A',90),row('B',100),row('C',80)]
        now=[row('A',90),row('B',100),row('C',110)]
        results=cross_windows(prior,now)
        self.assertEqual(results[0]['improvement_percent'],20)
        self.assertEqual(results[2]['improvement_percent'],-10)
