import unittest
from unittest.mock import patch

import numpy as np
from astropy.time import Time,TimeDelta
from types import SimpleNamespace

from atmosphere.swarm_observed_density_replay import AlongTrackDensityReplay
from atmosphere.msis_density_provider import MsisDrivers
from run_swarm_density_orbit_replay_v95 import Msise00Provider


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.epoch=Time('2023-03-24T06:59:52',scale='utc')
        self.times=self.epoch+TimeDelta([-22,8,38,68],format='sec')
        self.receipts=[]

    def replay(self,valid=(True,True,True,True),ids=(1,2,3,4)):
        return AlongTrackDensityReplay(self.epoch,self.times,[1e-12,2e-12,4e-12,8e-12],
                                       valid,ids,self.receipts.append)

    def test_interpolation_inside_observation_brackets(self):
        replay=self.replay()
        rec=replay.sample(23)
        self.assertEqual((rec['left_id'],rec['right_id']),(2,3))
        self.assertAlmostEqual(rec['weight_right'],.5,places=10)
        self.assertAlmostEqual(rec['density_kg_m3']/1e-12,3.,places=10)
        replay.validate_span(0,60)

    def test_exact_node_and_no_extrapolation(self):
        replay=self.replay()
        self.assertEqual(replay.sample(replay.seconds[-1])['density_kg_m3'],8e-12)
        for t in (-23,69,float('nan')):
            with self.assertRaisesRegex(ValueError,'outside'):
                replay.sample(t)

    def test_invalid_or_missing_sample_stops_span(self):
        with self.assertRaisesRegex(ValueError,'invalid observation'):
            self.replay((True,True,False,True)).validate_span(0,60)
        with self.assertRaisesRegex(ValueError,'missing observation'):
            self.replay(ids=(1,2,4,5)).validate_span(0,60)

    def test_query_time_is_source_of_density_and_is_logged(self):
        replay=self.replay()
        time=self.epoch+TimeDelta(23,format='sec')
        values=[replay.density_kg_m3(SimpleNamespace(utc=time,position_itrs_m=p))
                for p in ([1,2,3],[4,5,6])]
        self.assertEqual(values[0],values[1])
        self.assertEqual(len(self.receipts),2)

    def test_query_failure_logged(self):
        replay=self.replay()
        with self.assertRaises(ValueError):
            replay.density_kg_m3(SimpleNamespace(utc=self.epoch-TimeDelta(23,format='sec')))
        self.assertIn('failure',self.receipts[0])

    def test_msise00_backend_and_units(self):
        fixed=MsisDrivers(151.,158.,(73,94,207,154,132,30,15),'test')
        with patch('atmosphere.msis_density_provider.pymsis.calculate',return_value=np.full((1,11),1e-12)) as calc:
            provider=Msise00Provider(SimpleNamespace(at=lambda _:fixed))
            result=provider.query_batch(Time([self.epoch]),[12.],[34.],[480000.])[0]
            self.assertEqual(calc.call_args.kwargs['version'],'0')
            np.testing.assert_array_equal(calc.call_args.args[3],[480.])
            self.assertEqual(result.rho_kg_m3,1e-12)
            self.assertIn('NRLMSISE-00',result.model)


if __name__=='__main__':
    unittest.main(verbosity=2)
