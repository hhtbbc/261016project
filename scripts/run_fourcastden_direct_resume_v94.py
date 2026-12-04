"""Ten-step Direct continuation. Dry-run uses a mock, execute requires authorized 4090D."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import resource
import signal
import sys
from tempfile import TemporaryDirectory
import time
import traceback

import numpy as np

from fourcastden.logden import decode_physical
from resume_end_to_end_orbit_v94_gpu import AUTHOR, CONFIG, EX, PREFIX, ROOT, bind_assets, digest_array
from run_end_to_end_orbit_v94 import APPROVED

R2 = ROOT/'results/end_to_end_orbit_prediction_v94/gpu_resume_r2'
PUBLISHED = ROOT/'data/processed/end_to_end_orbit_prediction_v94/2023-03-23_Direct_full.npz'
LOCK = EX/'gpu_resume_once.json'
RUNTIME = EX/'gpu_resume_runtime.json'
STEPS = EX/'gpu_resume_steps.json'
FAILURE = EX/'gpu_resume_failure.json'
JOURNAL = EX/'gpu_resume_progress.jsonl'
STOP_S = 600
MEMORY = 4*2**30
PHYS = (171,36,72)
TARGETS = tuple(datetime(2023,3,23,hour).isoformat() for hour in range(4,14))


def sha(path):
    from hashlib import sha256
    h=sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(4*2**20),b''):
            h.update(block)
    return h.hexdigest()


def require_digest(path, wanted):
    if sha(path)!=wanted:
        raise ValueError(f'SHA256 mismatch: {path.name}')


def safe(path):
    if path.resolve()!=path or not path.is_relative_to(ROOT):
        raise ValueError(f'Path is not a direct project-local target: {path.name}')
    return path


def new_json(path, payload):
    with safe(path).open('x') as handle:
        json.dump(payload,handle,indent=2,allow_nan=False)
        handle.write('\n')


def require_array(name, value, shape):
    if value.shape!=shape or value.dtype!=np.float32:
        raise ValueError(f'{name}: unexpected shape or dtype')
    if not np.isfinite(value).all():
        raise ValueError(f'{name}: nonfinite')


def conditions(real, drivers):
    """Create the only data interface the recurrent loop is permitted to ingest."""
    if real.shape!=(13,177,36,72):
        raise ValueError('Invalid author row shape')
    require_array('conditions',drivers,(13,4))
    auxiliary=real[3:,171:].copy()
    require_array('target auxiliary',auxiliary,(10,6,36,72))
    return auxiliary,drivers[3:].copy()


def run_steps(prefix, auxiliary, drivers, means, stds, forward, guard, record):
    """Run ten H=0, flow=False forwards from saved 03 UTC without target physics."""
    require_array('saved prefix',prefix,(1,3,*PHYS))
    require_array('auxiliary',auxiliary,(10,6,36,72))
    require_array('conditions',drivers,(10,4))
    if (means.shape!=stds.shape or means.shape!=(174,1,1) or
            not np.isfinite(means).all() or not np.isfinite(stds).all() or (stds<=0).any()):
        raise ValueError('Invalid author normalization')
    decode_physical(prefix,means[:171],stds[:171])
    states=[x.copy() for x in prefix[0]]
    trace_inputs,trace_conditions,trace_outputs=[],[],[]
    for i, epoch in enumerate(TARGETS):
        guard()
        previous=states[-1]
        x=np.concatenate((previous,auxiliary[i]),axis=0)[None]
        scalar=drivers[i:i+1,None,:].copy()
        previous_sha=digest_array(previous)
        input_sha=digest_array(x)
        driver_sha=digest_array(scalar)
        record(dict(event='forward_started',target_UTC=epoch,previous_state_SHA256=previous_sha,
                    input_SHA256=input_sha,condition_SHA256=driver_sha))
        predicted, elapsed_ms=forward(x,scalar)
        guard()
        require_array('Direct output',predicted,(1,*PHYS))
        if not np.isfinite(elapsed_ms) or elapsed_ms<0:
            raise ValueError('Invalid forward timing')
        physical=decode_physical(predicted,means[:171],stds[:171])
        if digest_array(x)!=input_sha or digest_array(scalar)!=driver_sha:
            raise ValueError('Forward mutated its host inputs')
        state=predicted[0].copy()
        states.append(state)
        trace_inputs.append(x[0])
        trace_conditions.append(scalar.reshape(4))
        trace_outputs.append(state)
        record(dict(event='forward_validated',target_UTC=epoch,previous_state_SHA256=previous_sha,
                    physical_input_matches_previous=bool(np.array_equal(x[0,:171],previous)),
                    input_SHA256=input_sha, auxiliary_SHA256=digest_array(auxiliary[i]),
                    normalized_conditions=scalar.ravel().tolist(),condition_SHA256=driver_sha,
                    output_SHA256=digest_array(state),forward_ms=float(elapsed_ms),finite=True,
                    min_DEN_g_cm3=float(physical[:,142:].min())))
    return dict(pred=np.stack(states)[None],means=means,stds=stds,inputs=np.stack(trace_inputs),
                scalars=np.stack(trace_conditions),raw_network=np.stack(trace_outputs),
                UTC=np.array([f'2023-03-23T{h:02d}:00:00' for h in range(1,14)]))


def hardware_gate(torch, authorized):
    if not authorized:
        raise RuntimeError('Explicit authorization flag for the 4090D execution is required')
    if not torch.cuda.is_available() or torch.cuda.device_count()!=1:
        raise RuntimeError('Require exactly one CUDA device exposed to this process')
    name=torch.cuda.get_device_name(0)
    if 'RTX 4090D' not in name.replace('4090 D','4090D'):
        raise RuntimeError('Only the authorized RTX 4090D is admitted')
    free,total=torch.cuda.mem_get_info(0)
    if free<MEMORY:
        raise RuntimeError('Less than 4 GiB of free device memory')
    return name,free,total


def guard_budget(elapsed, rss_bytes, reserved_bytes=0, device_delta_bytes=0):
    if elapsed>=STOP_S:
        raise RuntimeError('GPU-stage wall clock limit')
    if rss_bytes>=MEMORY:
        raise RuntimeError('RSS limit')
    if max(reserved_bytes,device_delta_bytes)>=MEMORY:
        raise RuntimeError('GPU memory limit')


def load_author_inputs(frames, work):
    sys.path.insert(0,str(AUTHOR))
    from utils.YParams import YParams
    from dataset.dataset_tiegcm import TGCMDataset

    view=work/'data_view'
    view.mkdir()
    for path in frames:
        (view/path.name).symlink_to(path)
    params=YParams(str(CONFIG),'afno_inference')
    if (params.n_history,params.n_prediction,params.n_in_channels,params.n_out_channels,params.n_in_indices,
            params.dt,params.flow,params.log_DEN,params.perturb)!=(0,2,177,171,4,1,False,False,False):
        raise ValueError('Direct author configuration contract changed')
    params['two_step_training']=False
    params['test_data_path']=str(view)
    params['experiment_dir']=str(work)
    dataset=TGCMDataset(params,str(view),train=False)
    if [t.isoformat() for t in dataset.epochs]!=[f'2023-03-23T{h:02d}:00:00' for h in range(1,14)]:
        raise ValueError('Author epochs do not match 01–13 UTC')
    real,driver,_,stds,means=dataset.get_data(list(range(13)),inference=True)
    with np.load(PREFIX,allow_pickle=False) as saved:
        prefix=saved['pred'].copy()
        np.testing.assert_array_equal(saved['means'],means)
        np.testing.assert_array_equal(saved['stds'],stds)
    np.testing.assert_array_equal(prefix[0,0],real[0,:171].numpy())
    if np.array_equal(prefix[0,2],real[2,:171].numpy()):
        raise ValueError('03 UTC forecast state equals contemporaneous author truth')
    return params,prefix,real.numpy(),driver.numpy(),means,stds


def prepare(work):
    frames=bind_assets()
    manifest={name:wanted for name,wanted in APPROVED.items()}
    frozen=json.loads((CONFIG.parent/'protected.json').read_text())
    prefixes=('data/processed/static/','third_party/FourCastDEN_linux/')
    for path in sorted(p for p in frozen if p.startswith(prefixes)):
        require_digest(ROOT/path,frozen[path])
        manifest[path]=frozen[path]
    for frame in frames:
        manifest[str(frame.relative_to(ROOT))]=sha(frame)
    for relative in ('inference/inference.py','models/afnonet.py','dataset/dataset_tiegcm.py','utils/YParams.py'):
        path=AUTHOR/relative
        manifest[str(path.relative_to(ROOT))]=sha(path)
    for path in (Path(__file__).resolve(),ROOT/'src/fourcastden/logden.py',
                 ROOT/'scripts/resume_end_to_end_orbit_v94_gpu.py'):
        manifest[str(path.relative_to(ROOT))]=sha(path)
    return manifest,load_author_inputs(frames,work)


def mock_direct(x, scalar):
    """Only perturb a TN channel; density feedback remains exactly its prior value."""
    result=x[:,:171].copy()
    result[:,0] += np.float32(0.0001)*(x[:,171] + scalar[0,0,0])
    return result,0.0


def dry_run():
    started=time.monotonic()
    with TemporaryDirectory(prefix='direct_mock_',dir=safe(R2)) as folder:
        manifest,(_,prefix,real,drivers,means,stds)=prepare(Path(folder))
        events=[]
        ordinary=run_steps(prefix,*conditions(real,drivers),means,stds,mock_direct,lambda:None,events.append)
        poisoned=real.copy()
        poisoned[3:,:171]=np.nan
        verification=[]
        alternate=run_steps(prefix,*conditions(poisoned,drivers),means,stds,mock_direct,lambda:None,verification.append)
        for key in ('pred','inputs','scalars','raw_network'):
            np.testing.assert_array_equal(ordinary[key],alternate[key],err_msg=key)
        np.testing.assert_array_equal(ordinary['pred'][:,:3],prefix)
        if events!=verification:
            raise ValueError('Mock traces differ after poisoning')
    new_json(R2/'mock_validation.json',dict(status='MOCK_ONLY_PASS',mock_forwards_per_scenario=10,
        scenarios=2,actual_neural_forwards=0,observation_density_reads=0,orbit_groups=0,
        prefix_exact=True,input_and_mock_output_poison_invariant=True,shape=list(ordinary['pred'].shape),
        input_asset_SHA256=manifest,trace=events,wall_s=time.monotonic()-started,
        peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    print('MOCK_ONLY_PASS: 10 forwards per scenario; no neural inference')


def execute(authorized):
    import torch
    # Admission failures before the lease do not consume a formal attempt.
    device,free,total=hardware_gate(torch,authorized)
    for path in (LOCK,RUNTIME,STEPS,FAILURE,JOURNAL,PUBLISHED):
        if safe(path).exists():
            raise FileExistsError(f'Formal attempt/output already exists: {path.name}')
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.set_float32_matmul_precision('highest')
    torch.set_num_threads(4)
    # Leave half a GiB for driver/context allocations outside the PyTorch allocator.
    torch.cuda.set_per_process_memory_fraction((MEMORY-512*2**20)/total,device=0)
    with TemporaryDirectory(prefix='direct_gpu_',dir=safe(R2)) as folder:
        work=Path(folder)
        manifest,(params,prefix,real,drivers,means,stds)=prepare(work)
        auxiliary,scalars=conditions(real,drivers)
        del real,drivers
        decode_physical(prefix,means[:171],stds[:171])
        guard_budget(0,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
        require_digest(ROOT/'models/checkpoints/author/Direct_ckpt.tar',
                       APPROVED['models/checkpoints/author/Direct_ckpt.tar'])
        new_json(LOCK,dict(device=device,authorized=True,forwards=10,no_retry=True,assets_SHA256=manifest))
        started=time.monotonic()
        events=[]
        attempted=0
        validated=0
        max_device_delta=0
        def guard():
            nonlocal max_device_delta
            current_free,_=torch.cuda.mem_get_info(0)
            max_device_delta=max(max_device_delta,free-current_free)
            guard_budget(time.monotonic()-started,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                         torch.cuda.max_memory_reserved(0),max_device_delta)

        def interrupted(signum, frame):
            raise RuntimeError(f'GPU-stage interrupted by signal {signum}')

        previous_handlers={sig:signal.signal(sig,interrupted) for sig in (signal.SIGALRM,signal.SIGTERM)}
        signal.alarm(STOP_S)
        try:
            torch.cuda.reset_peak_memory_stats(0)
            guard()
            from inference.inference import TGCMForecast
            # Author constructor builds AFNONet and invokes load_state_dict with strict=True default.
            initial=time.monotonic()
            forecast=TGCMForecast(params)
            torch.cuda.synchronize(0)
            loading_s=time.monotonic()-initial
            if (forecast.flow or forecast.model.training or len(list(forecast.model.parameters()))==0 or
                    any(p.dtype!=torch.float32 or p.device!=torch.device('cuda:0')
                        for p in forecast.model.parameters())):
                raise ValueError('Author model is not an eval-mode FP32 CUDA Direct model')
            guard()

            with safe(JOURNAL).open('x',buffering=1) as journal:
                def record(row):
                    nonlocal validated
                    events.append(row)
                    journal.write(json.dumps(row,allow_nan=False)+'\n')
                    journal.flush()
                    os.fsync(journal.fileno())
                    if row['event']=='forward_validated':
                        validated+=1

                def forward(x, conditions_1d):
                    nonlocal attempted
                    x_gpu=torch.from_numpy(x).to('cuda:0')
                    scalar_gpu=torch.from_numpy(conditions_1d).to('cuda:0')
                    t0,t1=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
                    t0.record()
                    attempted+=1
                    with torch.inference_mode():
                        out=forecast.forecast(x_gpu,scalar_gpu)
                    t1.record()
                    t1.synchronize()
                    if out.device!=torch.device('cuda:0') or out.dtype!=torch.float32:
                        raise ValueError('Unexpected model output dtype/device')
                    return out.cpu().numpy(),t0.elapsed_time(t1)

                output=run_steps(prefix,auxiliary,scalars,means,stds,forward,guard,record)
            if attempted!=10 or validated!=10 or output['pred'].shape!=(1,13,*PHYS):
                raise RuntimeError('Incomplete Direct continuation')
            np.testing.assert_array_equal(output['pred'][:,:3],prefix)
            new_json(STEPS,events)
            safe(PUBLISHED.parent).mkdir(exist_ok=True)
            staged=work/'forecast.npz'
            np.savez_compressed(staged,**output)
            output_sha=sha(staged)
            guard()
            os.link(staged,safe(PUBLISHED))
            new_json(RUNTIME,dict(status='PASS',labels=['CONDITIONAL_HINDCAST'],device=device,
                formal_forwards=attempted,completed_steps=validated,prior_forward_count=2,
                sequence_UTC=output['UTC'].tolist(),FP32=True,TF32=False,model_load_s=loading_s,
                elapsed_s=time.monotonic()-started,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                peak_GPU_allocated_bytes=torch.cuda.max_memory_allocated(0),
                peak_GPU_reserved_bytes=torch.cuda.max_memory_reserved(0),max_device_used_delta_bytes=max_device_delta,
                result_SHA256=output_sha,steps_SHA256=sha(STEPS),input_assets_SHA256=manifest,
                future_physical_truth_used=False,actual_GPU_output_poisoning_performed=False))
        except BaseException:
            signal.alarm(0)
            new_json(FAILURE,dict(status='FAIL',attempted_forwards=attempted,validated_steps=validated,
                events=events,traceback=traceback.format_exc(),no_retry=True,
                elapsed_s=time.monotonic()-started,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                peak_GPU_reserved_bytes=torch.cuda.max_memory_reserved(0),max_device_used_delta_bytes=max_device_delta))
            raise
        finally:
            signal.alarm(0)
            for sig,handler in previous_handlers.items():
                signal.signal(sig,handler)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run',action='store_true')
    mode.add_argument('--execute',action='store_true')
    parser.add_argument('--authorize-rtx4090d',action='store_true')
    args=parser.parse_args()
    if args.dry_run:
        dry_run()
    else:
        execute(args.authorize_rtx4090d)


if __name__=='__main__':
    main()
