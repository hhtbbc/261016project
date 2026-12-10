from unittest import TestCase
from unittest.mock import patch

import numpy as np

import run_swarm_ai_density_orbit_v103 as run
from analyze_swarm_ai_density_orbit_v103 import squared_terms


class JanuaryWindowTest(TestCase):
    def test_process_binding_uses_january_assets_and_registry(self):
        previous=run.prior.sha(run.ROOT/'scripts/run_swarm_ai_density_orbit_v102.py')
        fields=run.bind()
        self.assertEqual(fields.AUTHOR_TIME,'2023-01-04T06:00:00')
        self.assertEqual(fields.day_file(6).name,'2023_01_04_060000.npz')
        self.assertEqual(fields.DIRECT.name,'2023-01-04_Direct.npz')
        self.assertEqual(run.core.prior.APPROVED[run.CDF],run.EXPECTED[run.CDF])
        self.assertEqual(run.prior.sha(run.ROOT/'scripts/run_swarm_ai_density_orbit_v102.py'),previous)

    def test_pre_t0_records_reject_wrong_date_without_density_read(self):
        fields=run.bind()
        with patch.object(fields.cdflib,'CDF') as cdf, patch.object(fields,'bounded_density') as read:
            reader=cdf.return_value.__enter__.return_value
            reader.varget.return_value=np.zeros(720)
            with patch.object(fields.cdflib.cdfepoch,'to_datetime',return_value=(
                np.datetime64('2023-03-24T01:00:00')+np.arange(720)*np.timedelta64(30,'s'))):
                with self.assertRaises(AssertionError):
                    fields.history()
            read.assert_not_called()

    def test_error_cross_term_sign_and_closure(self):
        raw=np.array([[3.,0.,0.],[3.,0.,0.]])
        displacement=np.array([[-1.,0.,0.],[-2.,0.,0.]])
        cross,squared,delta=squared_terms(raw,displacement)
        self.assertEqual((cross,squared,delta),(-9.,2.5,-6.5))
        self.assertEqual(squared_terms(raw,-displacement),(9.,2.5,11.5))
