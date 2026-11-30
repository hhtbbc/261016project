"""One-shot V69 production runs using the validated V68 supervisor."""
from datetime import timezone
from uuid import uuid4
from produce_events_v68 import (
    A67, ARMS, B_FILE, B_SHA, ELF, ELF_SHA, H, ROOT, V37, V51, V62, V64, SEED,
    PLAN, annual, at, env, execute, execution_lock, forcing, load, pin, prepare,
    read_csv, require, sha, write_once, OUT as V68,
)
from check_external_evidence_v55 import check
import subprocess

BASE='628d3b7ab36b0429692874c5fb01ae4378844f22'
OUT=ROOT/'experiments/thermosphere_local_time_aligned_v69'
SUMMER=ROOT/'experiments/thermosphere_summer_2021_factorial_v69'
LOCAL=OUT/'data_local'
BLOCAL=SUMMER/'data_local'
EVENTS={'VAL5':('disturbed_20240416T18','2024-04-03','2024-04-22',19,7.),
        'VAL6':('quiet_20240527T15','2024-05-13','2024-05-30',17,2.)}


def pinned(p):
    require(p.resolve()==p and p.read_bytes()==subprocess.check_output(
        ['git','show',f'{BASE}:{p.relative_to(ROOT)}'],cwd=ROOT),'Frozen '+p.name)
    return p


def main():
    pin(V37)
    require(not OUT.exists() and not SUMMER.exists(),'New V69 directories only')
    for root,local in ((OUT,LOCAL),(SUMMER,BLOCAL)):
        require(root.resolve()==root,'Output root')
        root.mkdir()
        local.mkdir(mode=0o700)
        (root/'run_receipts').mkdir()
    (OUT/'prepared_configs').mkdir()
    write_once(OUT/'execution_authorization.json',dict(events=EVENTS,MPI=4,OMP=1,
        max_production_launches=3,debug_limit=1,training_limit=6,GPU=0,
        production_wall_s=6000,RSS_GiB=4,raw_output_GiB=8,V55=check()['candidates']))
    kp,solar,_,_=annual()
    c={r['event_id']:r for r in read_csv(pinned(V62/'geomagnetic_event_candidates.csv'))}
    historical=load(pinned(V64/'next_dataset_production_plan.json'))['roles']
    conflicts={r['event'] for g in historical.values() for r in g}
    conflicts.update(load(pinned(V64/'event_exposure_registry.json')))
    conflicts.update(('disturbed_20250529T00','quiet_20251025T09','disturbed_20251112T00'))
    prepared={}
    for tag,(event,*_) in EVENTS.items():
        try:
            r=c[event]
            require(event not in conflicts,'Previously exposed event')
            for day in ['2021-06-21','2021-12-21','2022-06-21','2022-12-21']:
                require(not r['model_start'][:10]<=day<=r['model_end'][:10],'V37 intersection')
            for name in conflicts|({a[0] for a in EVENTS.values()}-{event}):
                b=c[name]
                require(r['model_end']<=b['model_start'] or b['model_end']<=r['model_start'],
                        'Run time intersection with '+name)
                x,y=sorted((r,b),key=lambda a:a['buffer_start'])
                require(at(y['buffer_start'])-at(x['buffer_end_exclusive'])>=72*H,
                        'Event support intersection with '+name)
            plan=dict(event=event,start=r['model_start'],end=r['model_end'],
                      cutoffs=r['prediction_cutoffs'].split(';'),core_start=r['core_start'],
                      core_end_exclusive=r['core_end_exclusive'],support_start=r['buffer_start'],
                      support_end=r['buffer_end_exclusive'])
            require(len(plan['cutoffs'])=={'VAL5':5,'VAL6':4}[tag],'Cutoff identity')
            prepared[tag]=prepare(tag,EVENTS[tag],plan,r,kp,solar,out=OUT,private=LOCAL,
                                   role='MODEL_SELECTION_VALIDATION_FRESH_V69')
        except (ValueError,KeyError,OSError) as e:
            write_once(OUT/f'{tag}_preflight_failure.json',dict(error=str(e),launches=0))
    write_once(OUT/'validation_event_registry.json',dict(
        prepared=list(prepared), prior_roles=sorted(conflicts), seed='mareqx smax seasonal proxy',
        spinup='14 days is a screen, convergence is unproven'))
    with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
        for tag,job in prepared.items():
            try:
                execute(tag,job,OUT,LOCAL,SEED,(80,0,0),'MODEL_SELECTION_VALIDATION_FRESH_V69',solar,kp)
            except (OSError,ValueError) as e:
                print('ENGINEERING_FAIL',tag,repr(e),flush=True)
                break
        try:
            a=load(pinned(A67/'summer_run_receipts.json'))['A1']
            seed=V51/ARMS['A1'][1]
            clock,seed_sha=ARMS['A1'][2:]
            source=ROOT/a['directory']/'input.inp'
            require(a['run_id']=='a938ae2659a24065b13193052db40199' and a['engineering']=='PASS'
                    and sha(source)==a['input_SHA256']['input.inp']
                    and sha(seed)==seed_sha==a['input_SHA256']['seed.nc']
                    and sha(ELF)==ELF_SHA==a['model_SHA256']
                    and B_FILE.resolve()==B_FILE and sha(B_FILE)==B_SHA,'B1 input identity')
            deck=SUMMER/'B1_input.inp'
            deck.write_bytes(source.read_bytes())
            gp=BLOCAL/'gpi.nc'
            gp.write_bytes(B_FILE.read_bytes())
            gp.chmod(0o400)
            fills={at(d+'T00:00:00Z').replace(tzinfo=timezone.utc):v
                   for d,v in [('2021-05-09',76.2),('2021-06-16',80.25)]}
            require(not fills.keys()&solar.keys(),'Original observed gaps')
            driver=forcing(BLOCAL,PLAN,kp,solar|fills)
            run=BLOCAL/'b1'
            require(len(str(run/'seed.nc').encode())<120,'SOURCE path')
            spec=dict(executable={'path':str(ELF.relative_to(ROOT)),'SHA256':ELF_SHA},
                     mpirun={'path':'.envs/tiegcm/bin/mpirun'},input={'SHA256':sha(deck)},
                     seed_sha256=seed_sha,gpi_sha256=B_SHA)
            write_once(SUMMER/'execution_authorization.json',dict(
                A1=a['run_id'],deck_byte_identical=True,seed_SHA256=seed_sha,
                GPI_SHA256=B_SHA,role='PHYSICS_SENSITIVITY_ONLY',launch_limit=1))
            execute('B1',(run,PLAN|{'event_id':'summer2021_B1_driver_only'},spec,deck,gp,driver),
                    SUMMER,BLOCAL,seed,clock,'PHYSICS_SENSITIVITY_ONLY',solar|fills,kp)
        except (OSError,ValueError) as e:
            write_once(SUMMER/'B1_stop.json',dict(error=repr(e)))
            raise


if __name__=='__main__':
    main()
