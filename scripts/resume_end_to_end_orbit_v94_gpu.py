"""Read-only asset and author input preflight for the V94 GPU resume."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import resource
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import numpy as np

from run_end_to_end_orbit_v94 import APPROVED, EX, RAW, ROOT
from audit_multidate_v93 import digest, load

OUT = ROOT/'results/end_to_end_orbit_prediction_v94/gpu_resume'
AUTHOR = ROOT/'third_party/FourCastDEN_linux'
CONFIG = EX.parent/'fourcastden_four_model_multidate_v1/Direct.yaml'
PREFIX = ROOT/'data/processed/fourcastden_four_model_multidate_v1/2023-03-23_Direct.npz'


def probe():
    import torch
    smi = shutil.which('nvidia-smi')
    result = None if not smi else subprocess.run(
        [smi,'--query-gpu=name,memory.total,memory.used','--format=csv,noheader,nounits'],
        text=True,capture_output=True,timeout=15,check=False)
    visible = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    # Record model names only. Host IDs and connection details are excluded.
    host_models = set()
    for info in Path('/proc/driver/nvidia/gpus').glob('*/information'):
        host_models.update(line.partition(':')[2].strip() for line in info.read_text().splitlines()
                           if line.startswith('Model:'))
    return dict(torch_version=torch.__version__,cuda_build=torch.version.cuda,
        cuda_available=torch.cuda.is_available(),devices=visible,device_count=len(visible),
        nvidia_smi_present=bool(smi),nvidia_smi_result=None if result is None else result.stdout.strip(),
        nvidia_smi_exit=None if result is None else result.returncode,
        kernel_inventory_only=sorted(host_models),
        nvidia_device_nodes=[p.name for p in sorted(Path('/dev').glob('nvidia*'))],
        kubernetes_container='kubepods' in Path('/proc/1/cgroup').read_text(),
        approved_4090d_visible=any('4090 D' in x or '4090D' in x for x in visible))


def digest_array(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def assemble_input(previous, target_row, target_scalars):
    """Mirror the H=0 Direct channel and scalar slices in TGCMForecast.inference."""
    if previous.shape!=(171,36,72) or target_row.shape!=(177,36,72) or target_scalars.shape!=(4,):
        raise ValueError('Unexpected Direct input shape')
    return np.concatenate((previous,target_row[171:]),axis=0)[None],target_scalars.reshape(1,1,4)


def bind_assets():
    receipt=load(EX/'range_receipt.json')
    identity=load(EX/'input_identity.json')
    if len(receipt['passed'])!=10 or receipt['failure'] is not None:
        raise ValueError('Author fields have not been accepted')
    for name, sha in APPROVED.items():
        if digest(ROOT/name)!=sha:
            raise ValueError(f'Identity mismatch: {name}')
    frames={}
    for row in identity['details']['author_frame_inventory']:
        path=(ROOT/row['path']).resolve()
        path.relative_to(ROOT)
        if digest(path)!=row['sha256']:
            raise ValueError(f'Existing author frame changed: {path.name}')
        frames[path.name]=path
    for row in receipt['passed']:
        path=(RAW/row['file']).resolve()
        path.relative_to(ROOT)
        if digest(path)!=row['sha256']:
            raise ValueError(f'Accepted author frame changed: {path.name}')
        frames[path.name]=path
    names=[f'2023_03_23_{h:02d}0000.npz' for h in range(1,14)]
    return [frames[name] for name in names]


def audit_author_inputs(frames):
    sys.path.insert(0,str(AUTHOR))
    from utils.YParams import YParams
    from dataset.dataset_tiegcm import TGCMDataset

    with TemporaryDirectory(prefix='author_data_view_',dir=OUT) as folder:
        for frame in frames:
            (Path(folder)/frame.name).symlink_to(frame)
        params=YParams(str(CONFIG),'afno_inference')
        params['two_step_training']=False
        dataset=TGCMDataset(params,folder,train=False)
        epochs=[datetime(2023,3,23,hour) for hour in range(1,14)]
        if dataset.epochs!=epochs:
            raise ValueError('Author loader epoch mismatch')
        inputs,drivers,_,stds,means=dataset.get_data(list(range(13)),inference=True)
    real,scalars=inputs.numpy(),drivers.numpy()
    if real.shape!=(13,177,36,72) or scalars.shape!=(13,4):
        raise ValueError('Author preprocessing contract mismatch')
    with np.load(PREFIX,allow_pickle=False) as prefix:
        prediction=prefix['pred'][0]
        np.testing.assert_array_equal(prediction[0],real[0,:171])
        np.testing.assert_array_equal(prefix['means'],means)
        np.testing.assert_array_equal(prefix['stds'],stds)
    if prediction.shape!=(3,171,36,72) or not np.isfinite(prediction).all():
        raise ValueError('Saved prefix is incomplete')
    if np.array_equal(prediction[-1],real[2,:171]):
        raise ValueError('Saved 03 UTC state is indistinguishable from 03 UTC truth')
    rows=[]
    for index in range(3,13):
        # Use the same fixed 03 UTC state to test assembly independently for all ten
        # target hours. These are input cases, not a substitute forecast sequence.
        baseline,driver=assemble_input(prediction[-1],real[index],scalars[index])
        poisoned=real[index].copy()
        poisoned[:171]=np.nan
        x,y=assemble_input(prediction[-1],poisoned,scalars[index])
        np.testing.assert_array_equal(x,baseline)
        np.testing.assert_array_equal(y,driver)
        rows.append(dict(target_UTC=epochs[index].isoformat(),aux_SHA256=digest_array(real[index,171:]),
                         scalars_SHA256=digest_array(driver),normalized_scalars=driver.ravel().tolist(),
                         assembled_input_SHA256=digest_array(baseline),future_physics_input_invariant=True))
    return dict(prefix_epochs_UTC=[x.isoformat() for x in epochs[:3]],prefix_03_SHA256=digest_array(prediction[-1]),
                prefix_03_distinct_from_truth=True,author_frame_count=len(epochs),
                normalized_means_stds_exact=True,input_cases=rows,actual_GPU_output_poisoning_performed=False)


def write_receipt(name,payload):
    with (OUT/name).open('x') as handle:
        json.dump(payload,handle,indent=2,allow_nan=False)
        handle.write('\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight',action='store_true',required=True,help='CPU diagnostics and input assembly only')
    parser.parse_args()
    if OUT.resolve()!=OUT or not OUT.is_dir():
        raise ValueError('Require project-local gpu_resume directory')
    started=time.perf_counter()
    gpu=probe()
    frames=bind_assets()
    audit=audit_author_inputs(frames)
    write_receipt('gpu_resume_preflight.json',dict(status='BLOCKED_NO_APPROVED_GPU' if not gpu['approved_4090d_visible']
        else 'PREFLIGHT_COMPLETE',gpu=gpu,author_input_audit=audit,actual_forwards=0,orbit_groups=0,
        observation_density_reads=0,calibration_fits=0,gpu_resume_lock_consumed=False,
        wall_s=time.perf_counter()-started,peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    print('V94 GPU resume preflight recorded; approved GPU:',gpu['approved_4090d_visible'])


if __name__=='__main__':
    main()
