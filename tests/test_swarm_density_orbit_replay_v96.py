import copy
import unittest

import numpy as np

from analyze_swarm_density_orbit_replay_v96 import comparison, dop_report, metrics
from run_swarm_density_orbit_replay_v96 import admission, jan_assets, prior, V95_EX


class V96Tests(unittest.TestCase):
    def test_v95_secondary_not_promoted(self):
        prior_gate=prior.read_json(V95_EX/'numerical_validation.json')
        frozen=copy.deepcopy(prior_gate)
        result=admission(prior_gate)
        self.assertFalse(result['original_V95_overall_pass'])
        self.assertEqual(result['secondary']['status'],'SECONDARY_NUMERICALLY_UNRESOLVED')
        self.assertGreater(result['secondary']['relative_percent'],1)
        self.assertEqual(prior_gate,frozen)

    def test_failing_primary_rejected(self):
        gate=prior.read_json(V95_EX/'numerical_validation.json')
        gate['pairs']['E1R-E3']['difference_m']=gate['pairs']['E1R-E3']['response_m']*.011
        with self.assertRaisesRegex(ValueError,'primary'):
            admission(gate)

    def test_horizon_counts_and_improvement_sign(self):
        t=np.arange(361)*60
        errors=np.linspace(0,1,361)
        phase='full'
        rac=np.column_stack((errors,errors*0,errors*0))
        a=metrics('2023-03-24','E1R',phase,t,errors,errors,rac)
        b=metrics('2023-03-24','E3',phase,t,errors*1.25,errors,rac*1.25)
        self.assertEqual([v['n'] for v in a],[61,181,361])
        self.assertEqual([v['terminal_m'] for v in a],[errors[60],errors[180],errors[360]])
        np.testing.assert_allclose([row['improvement_pct'] for row in comparison(a+b)],-25)

    def test_dop_pair_validation_is_distinct_from_single_validation(self):
        z=np.zeros((361,6))
        x=z.copy()
        x[:,0]=1
        track={('full','E3'):x,('dop853','E3'):x,('full','E1R'):z,('dop853','E1R'):z}
        self.assertTrue(dop_report(track)['passes_V95_threshold'])
        track['full','E3']=x+0.008
        self.assertFalse(dop_report(track)['passes_V95_threshold'])
        self.assertEqual(dop_report({})['status'],'NOT_COMPLETED')

    def test_existing_second_date_file_identities(self):
        sp3,cdf,driver=jan_assets()
        self.assertIn('20230104',sp3.name)
        self.assertIn('20230104',cdf.name)
        self.assertTrue(driver.is_file())


if __name__=='__main__':
    unittest.main(verbosity=2)
