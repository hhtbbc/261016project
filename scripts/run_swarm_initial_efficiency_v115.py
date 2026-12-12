"""One same-host max-step comparison using the frozen V114 B4 inputs."""
import argparse
from datetime import datetime
from importlib.metadata import version
import os
import platform
import time

import numpy as np
from astropy.time import Time

from run_swarm_multiday_density_orbit_v114 import Window, ROOT, core, frozen_config, calibration_for, v112, v113

TAG='swarm_initial_efficiency_v115'
EX,RAW,RES=(ROOT/folder/TAG for folder in ('experiments','data/raw','results'))
WINDOW=Window('20260623')
ORDER=('P0','P1')
LIMITS=dict(position_RMS_m=.10,max_position_m=.50,terminal_position_m=.50,max_velocity_m_s=.001)
OPTIONS={m:dict(v112.RK45,max_step=step) for m,step in zip(ORDER,(15,60))}


def freeze():
    cfg=frozen_config(WINDOW)
    cal=calibration_for(WINDOW,cfg)
    assets={}
    for method in ('B0','B3','B4'):
        track=WINDOW.raw/f'full_{method}.npz'
        receipt=core.read_json(WINDOW.ex/f'{method}_run.json')
        sha=core.sha(track)
        if sha!=receipt['trajectory_SHA256']:
            raise ValueError('Inherited track checksum changed')
        assets[method]=sha
    core.dump(EX/'protocol.json',dict(window=cfg['window'],date=WINDOW.day,order=ORDER,
        short_seconds=600,full_seconds=21600,settings=OPTIONS,limits=LIMITS,full_process_reduction_target_pct=20,
        labels=cfg['labels'],historical_track_sha256=assets,
        config_sha256=core.sha(WINDOW.ex/'config.json'),calibration_sha256=core.sha(WINDOW.ex/'calibration.json'),
        initial_sha256=cfg['initial_sha256'],multiplier=cal['multiplier'],logging='same V95 full RHS JSONL for P0 and P1',
        host=dict(machine=platform.machine(),kernel=platform.release(),
                  cpu=next((line.split(':',1)[1].strip() for line in open('/proc/cpuinfo') if line.startswith('model name')),None),
                  affinity_CPU_count=len(os.sched_getaffinity(0)),python=platform.python_version(),
                  packages={p:version(p) for p in ('numpy','scipy','astropy','pymsis')},
                  threads={key:os.getenv(key) for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS')})))


def propagate(method,phase,*,process_started=None):
    tick=process_started if process_started is not None else time.perf_counter()
    cfg=frozen_config(WINDOW)
    cal=calibration_for(WINDOW,cfg)
    protocol=core.read_json(EX/'protocol.json')
    if (protocol['settings']!=OPTIONS or protocol['limits']!=LIMITS
            or protocol['config_sha256']!=core.sha(WINDOW.ex/'config.json')
            or protocol['calibration_sha256']!=core.sha(WINDOW.ex/'calibration.json')):
        raise ValueError('Frozen configuration changed')
    if phase=='full':
        if not core.read_json(EX/'preflight.json')['passed']:
            raise ValueError('Short arc did not pass')
        if method=='P1' and not (EX/'full_P0.json').is_file():
            raise ValueError('Preserve preregistered execution order')
    for name,sha in cfg['assets'].items():
        if 'SP3ACOM' not in name and core.sha(ROOT/name)!=sha:
            raise ValueError('Propagation asset checksum mismatch')
    # Include setup consistently in the measured method process, no SP3 P/V access.
    core.configure_time_data()
    span=protocol[phase+'_seconds']
    epoch=Time(datetime.fromisoformat(cfg['window']['t0']))
    force=core.CommonForceModel(epoch,span)
    force.earth,rotation,gravity=v112.timed_earth(epoch,v112.kernel())
    frame=core.EarthFixedFrame(epoch)
    density=v113.ScaledDensity(v113.baseline(cfg),cal['multiplier'])
    initial=np.array(cfg['GCRS_si'])
    core.dump(EX/f'{phase}_{method}_once.json',dict(protocol_sha256=core.sha(EX/'protocol.json'),phase=phase,method=method))
    prep=time.perf_counter()-tick
    timing={}
    def solver(*args,**kwargs):
        start=time.perf_counter()
        result=core.propagate(*args,**kwargs)
        timing['core_s']=time.perf_counter()-start
        return result
    core.RAW=RAW
    core.run_arc(method,phase,solver,OPTIONS[method],epoch,initial,force,frame,lambda n,log:density,span)
    receipt=core.read_json(RAW/f'{phase}_{method}.json')
    track=RAW/f'{phase}_{method}.npz'
    with np.load(track,allow_pickle=False) as z:
        dt=np.diff(z['internal'])
        positive=bool(np.all(np.isfinite(z['drag'])) and np.all(z['drag'][:,1]>0))
        valid=bool(np.all(np.isfinite(z['states'])) and len(z['seconds'])==span//60+1)
    core.dump(EX/f'{phase}_{method}.json',dict(receipt,**timing,prep_s=prep,
         output_diagnostics_and_write_s=receipt['wall_s']-timing['core_s'],
         worker_s=time.perf_counter()-tick,step_s=dict(min=float(dt.min()),median=float(np.median(dt)),max=float(dt.max())),
         positive_output_density=positive,valid_states=valid,
         output_density_queries=span//60+1,earth_rotation=rotation.stats(),gravity=gravity.stats(),
         load_average_after=os.getloadavg()))


def short():
    for m in ORDER:
        propagate(m,'short')
    p,q=(np.load(RAW/f'short_{m}.npz',allow_pickle=False)['states'] for m in ORDER)
    dp=float(np.linalg.norm(p[:,:3]-q[:,:3],axis=1).max())
    dv=float(np.linalg.norm(p[:,3:]-q[:,3:],axis=1).max())
    a,b=[core.read_json(EX/f'short_{m}.json') for m in ORDER]
    checks=all(r['valid_states'] and r['positive_output_density'] and
               r['successful_rhs_density_queries']==r['nfev'] for r in (a,b))
    core.dump(EX/'preflight.json',dict(passed=checks and dp<=LIMITS['max_position_m'] and dv<=LIMITS['max_velocity_m_s'],
        max_position_m=dp,max_velocity_m_s=dv,RHS=[a['nfev'],b['nfev']],steps=[a['step_s'],b['step_s']]))


if __name__=='__main__':
    started=time.perf_counter()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','short',*ORDER))
    mode=parser.parse_args().mode
    if mode=='freeze':
        freeze()
    elif mode=='short':
        short()
    else:
        propagate(mode,'full',process_started=started)
