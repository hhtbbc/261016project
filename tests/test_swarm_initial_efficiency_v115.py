"""V115 one-factor settings and inclusive engineering limits."""
import unittest
from datetime import date
import numpy as np

from analyze_swarm_initial_efficiency_v115 import equivalence
from run_swarm_initial_efficiency_v115 import EX,LIMITS,OPTIONS,ORDER,core


class EfficiencyTests(unittest.TestCase):
    def test_fixed_tolerance_and_one_factor(self):
        self.assertEqual(ORDER,('P0','P1'))
        a,b=(OPTIONS[m].copy() for m in ORDER)
        self.assertEqual((a.pop('max_step'),b.pop('max_step')),(15,60))
        self.assertEqual(a,b)
        self.assertEqual(a['rtol'],1e-12)

    def test_numerical_equivalence_rejects_terminal_and_nonfinite(self):
        p=np.zeros((361,6))
        q=p.copy()
        q[-1,0]=.5
        _,flags=equivalence(p,q,LIMITS)
        self.assertTrue(all(flags.values()))
        q[-1,0]=.501
        _,flags=equivalence(p,q,LIMITS)
        self.assertFalse(flags['terminal_position_m'])
        q[0,2]=np.nan
        with self.assertRaisesRegex(ValueError,'finite'):
            equivalence(p,q,LIMITS)

    def test_candidate_spacing_and_unscored_state(self):
        path=EX/'candidate_windows.json'
        if not path.exists():
            self.skipTest('Candidate receipt not available')
        raw=core.read_json(path)
        first,last=[date.fromisoformat(x['date']) for x in raw['selected']]
        self.assertGreaterEqual((first-date(2026,6,23)).days,14)
        self.assertGreaterEqual((last-first).days,14)
        self.assertFalse(raw['used_future_PV_or_density_labels'])
        self.assertEqual(raw['propagation_count'],0)
