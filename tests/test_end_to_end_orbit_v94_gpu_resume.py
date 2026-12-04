"""CPU guard tests for the V94 Direct continuation preflight."""
import json
import unittest

import numpy as np

from resume_end_to_end_orbit_v94_gpu import EX, OUT, assemble_input


class ResumePreflight(unittest.TestCase):
    def test_feedback_and_target_conditions_in_author_shapes(self):
        state=np.full((171,36,72),3,dtype=np.float32)
        target=np.full((177,36,72),8,dtype=np.float32)
        scalars=np.arange(4,dtype=np.float32)
        model_input,condition=assemble_input(state,target,scalars)
        self.assertEqual(model_input.shape,(1,177,36,72))
        self.assertEqual(condition.shape,(1,1,4))
        np.testing.assert_array_equal(model_input[0,:171],state)
        np.testing.assert_array_equal(model_input[0,171:],target[171:])
        np.testing.assert_array_equal(condition.ravel(),scalars)

    def test_poisoned_physical_truth_does_not_change_input(self):
        state=np.zeros((171,36,72),dtype=np.float32)
        target=np.ones((177,36,72),dtype=np.float32)
        scalars=np.arange(4,dtype=np.float32)
        expected,expected_driver=assemble_input(state,target,scalars)
        target[:171]=np.nan
        actual,actual_driver=assemble_input(state,target,scalars)
        np.testing.assert_array_equal(actual,expected)
        np.testing.assert_array_equal(actual_driver,expected_driver)

    def test_invalid_channel_count(self):
        with self.assertRaisesRegex(ValueError,'shape'):
            assemble_input(np.zeros((170,36,72)),np.zeros((177,36,72)),np.zeros(4))

    def test_persisted_preflight_does_not_claim_forward_or_lock(self):
        receipt=json.loads((OUT/'gpu_resume_preflight.json').read_text())
        audit=receipt['author_input_audit']
        self.assertEqual(receipt['actual_forwards'],0)
        self.assertEqual(receipt['observation_density_reads'],0)
        self.assertFalse(receipt['gpu_resume_lock_consumed'])
        self.assertFalse((EX/'gpu_resume_once.json').exists())
        self.assertTrue(audit['normalized_means_stds_exact'])
        self.assertTrue(audit['prefix_03_distinct_from_truth'])
        self.assertEqual([row['target_UTC'][11:13] for row in audit['input_cases']],
                         [f'{h:02d}' for h in range(4,14)])
        self.assertFalse(audit['actual_GPU_output_poisoning_performed'])


if __name__=='__main__':
    unittest.main(verbosity=2)
