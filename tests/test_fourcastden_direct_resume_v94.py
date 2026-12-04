"""Verify the continuation and admission without invoking an actual model."""
import json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from pathlib import Path
import unittest

import numpy as np

from run_fourcastden_direct_resume_v94 import (
    LOCK, MEMORY, PUBLISHED, RUNTIME, STEPS, FAILURE, JOURNAL, PHYS, R2,
    TARGETS, conditions, guard_budget, hardware_gate, require_digest, run_steps,
)


class DirectResume(unittest.TestCase):
    def setUp(self):
        self.real=np.full((13,177,36,72),500,dtype=np.float32)
        self.real[:,171:]=np.arange(1,14,dtype=np.float32)[:,None,None,None]
        self.drivers=np.arange(52,dtype=np.float32).reshape(13,4)
        self.prefix=np.zeros((1,3,*PHYS),np.float32)
        self.prefix[0,:,0]=np.arange(1,4)[:,None,None]
        self.means=np.ones((174,1,1),np.float32)
        self.stds=np.ones_like(self.means)*2

    @staticmethod
    def prediction(x,scalar):
        z=x[:,:171].copy()
        z[:,0]+=x[:,171]+scalar[0,0,0]
        return z,1.

    def run_mock(self,real=None):
        return run_steps(self.prefix,*conditions(self.real if real is None else real,self.drivers),
                         self.means,self.stds,self.prediction,lambda:None,lambda _:None)

    def test_exact_feedback_prefix_and_target_hour(self):
        original=self.prefix.copy()
        result=self.run_mock()
        self.assertEqual(result['pred'].shape,(1,13,*PHYS))
        self.assertEqual(result['inputs'].shape,(10,177,36,72))
        self.assertEqual(result['UTC'][3:].tolist(),list(TARGETS))
        np.testing.assert_array_equal(self.prefix,original)
        np.testing.assert_array_equal(result['pred'][:,:3],original)
        np.testing.assert_array_equal(result['inputs'][:,:171],result['pred'][0,2:12])
        np.testing.assert_array_equal(result['inputs'][:,171:],self.real[3:,171:])
        np.testing.assert_array_equal(result['scalars'],self.drivers[3:])
        np.testing.assert_array_equal(result['raw_network'],result['pred'][0,3:])
        self.assertTrue(np.isfinite(result['pred']).all())

    def test_poison_future_physics_is_bitwise_invariant(self):
        unpoisoned=self.run_mock()
        poisoned=self.real.copy()
        poisoned[3:,:171]=np.nan
        alternative=self.run_mock(poisoned)
        for key in ('pred','inputs','raw_network','scalars'):
            np.testing.assert_array_equal(unpoisoned[key],alternative[key])

    def test_auxiliary_changes_are_not_ignored(self):
        different=self.real.copy()
        different[3,171]+=1
        self.assertFalse(np.array_equal(self.run_mock()['pred'][:,3],self.run_mock(different)['pred'][:,3]))

    def test_positive_density_uses_affine_denormalization(self):
        self.prefix[:,:,142:]=-.25
        events=[]
        run_steps(self.prefix,*conditions(self.real,self.drivers),self.means,self.stds,
                  self.prediction,lambda:None,events.append)
        self.assertEqual(sum(e['event']=='forward_started' for e in events),10)
        self.assertEqual([e['min_DEN_g_cm3'] for e in events if e['event']=='forward_validated'],[.5]*10)

    def test_bad_forward_stops_at_second_attempt(self):
        def damaged(kind,out):
            if kind=='wrong channels':
                return out[:,:170]
            out[0,142,0,0]=np.nan if kind=='nan' else -1
            return out

        for kind,error in [('nan','nonfinite'),('negative DEN','physical density'),('wrong channels','shape')]:
            with self.subTest(kind=kind):
                events,calls=[],[]
                def forward(x,s):
                    calls.append(1)
                    out,ms=self.prediction(x,s)
                    return (damaged(kind,out) if len(calls)==2 else out),ms

                with self.assertRaisesRegex(ValueError,error):
                    run_steps(self.prefix,*conditions(self.real,self.drivers),self.means,self.stds,
                              forward,lambda:None,events.append)
                self.assertEqual(len(calls),2)
                self.assertEqual([e['event'] for e in events],['forward_started','forward_validated','forward_started'])

    def test_bad_input_is_rejected_before_forward(self):
        with self.assertRaisesRegex(ValueError,'auxiliary'):
            run_steps(self.prefix,np.zeros((10,5,36,72),np.float32),self.drivers[3:],
                      self.means,self.stds,lambda *_:self.fail('forward'),lambda:None,lambda _:None)

    def test_sha_mismatch_is_rejected(self):
        with TemporaryDirectory(dir=R2) as folder:
            sample=Path(folder)/'weights_stub'
            sample.write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError,'SHA256 mismatch'):
                require_digest(sample,'0'*64)

    def test_gpu_admission_requires_device_approval_and_memory(self):
        for authorized,available,count,name,free,expected in [
            (False,True,1,'RTX 4090D',MEMORY,'authorization'),
            (True,False,0,'',MEMORY,'one CUDA'),
            (True,True,2,'RTX 4090D',MEMORY,'one CUDA'),
            (True,True,1,'A100',MEMORY,'4090D'),
            (True,True,1,'RTX 4090D',MEMORY-1,'free device'),
        ]:
            with self.subTest(expected=expected):
                cuda=SimpleNamespace(is_available=lambda:available,device_count=lambda:count,
                    get_device_name=lambda _:name,mem_get_info=lambda _:(free,24*2**30))
                with self.assertRaisesRegex(RuntimeError,expected):
                    hardware_gate(SimpleNamespace(cuda=cuda),authorized)

    def test_resource_limits_interrupt_before_more_forwards(self):
        for fields,expected in [((600,0,0,0),'wall clock'),((1,MEMORY,0,0),'RSS'),
                                ((1,0,MEMORY,0),'GPU memory'),((1,0,0,MEMORY),'GPU memory')]:
            with self.subTest(fields=fields),self.assertRaisesRegex(RuntimeError,expected):
                guard_budget(*fields)
        events=[]
        def guard():
            if events:
                guard_budget(600,0)
        with self.assertRaisesRegex(RuntimeError,'wall clock'):
            run_steps(self.prefix,*conditions(self.real,self.drivers),self.means,self.stds,
                      self.prediction,guard,events.append)
        self.assertEqual([e['event'] for e in events],['forward_started'])

    def test_saved_dry_run_receipt_and_absence_of_formal_artifacts(self):
        actual=json.loads((R2/'mock_validation.json').read_text())
        self.assertEqual(actual['status'],'MOCK_ONLY_PASS')
        self.assertEqual(actual['mock_forwards_per_scenario'],10)
        self.assertTrue(actual['input_and_mock_output_poison_invariant'])
        self.assertEqual(actual['actual_neural_forwards'],0)
        self.assertEqual(actual['observation_density_reads'],0)
        self.assertTrue(all(not p.exists() for p in (LOCK,PUBLISHED,RUNTIME,STEPS,FAILURE,JOURNAL)))


if __name__=='__main__':
    unittest.main(verbosity=2)
