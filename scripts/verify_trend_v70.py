"""Exercise the V70 inference and metric paths with synthetic targets before release."""
from pathlib import Path
import tempfile

import numpy as np
import torch

import evaluate_trend_v70 as candidate


def main():
    candidate.self_test()
    candidate.validate_alignment()
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    packets,_=candidate.model_packets()
    original=candidate.OUT
    local=original/'data_local'
    assert local.resolve()==local
    with tempfile.TemporaryDirectory(dir=local,prefix='synthetic_') as name:
        candidate.OUT=candidate.WORK=Path(name)
        rng=np.random.default_rng(44)
        x=np.exp(-19+rng.normal(0,.1,(3,*candidate.SHAPE)))
        daily=x.copy()
        base=candidate.build('base','baseline_worker_v69.c',())
        folder=candidate.WORK/'base_chroot'
        candidate.stage(folder,{'anchors.txt':x,'daily.bin':daily})
        b=np.frombuffer(candidate.worker(base,folder),dtype='<f8').reshape(5,3,*candidate.SHAPE)
        np.testing.assert_allclose(b[4],np.exp(candidate.trend(np.log(x))),rtol=7e-14)
        forecasts=[*b]
        checks={}
        for name,packet in packets.items():
            flags=['-DALIGNED_INPUT','-DLT_BACKGROUND']
            if name.startswith('TREND_'):
                flags.append('-DTREND_BACKGROUND')
            exe=candidate.build(name,'trend_worker_v70.c',flags)
            folder=candidate.WORK/f'{name}_chroot'
            candidate.stage(folder,{'anchors.txt':x},packet)
            field=np.frombuffer(candidate.worker(exe,folder),dtype='<f8').reshape(3,*candidate.SHAPE)
            checks[name]=candidate.independent_worker_check(x,field,packet,name)
            forecasts.append(field)
        sample=[dict(event_id='synthetic',cutoff_UTC='synthetic',lead_hours=h) for h in candidate.LEADS]
        threshold=np.full(29,np.median(x))
        n,error=candidate.metrics(x,np.array(forecasts),sample,np.linspace(-87.5,87.5,36),
                                   threshold,candidate.METHODS)
        decision=candidate.load(candidate.OUT/'scientific_decision.json')
        assert decision['candidate_pass'] is False
        candidate.save(original/'synthetic_independent_preflight.json',dict(
            C_vs_PyTorch_max_abs_log=checks,ordering=list(candidate.METHODS),
            baseline_matches_V69_C=True,synthetic_energy_rows=n,max_error=error,
            JSON_roundtrip=True,real_target_reads=0))


if __name__=='__main__':
    main()
