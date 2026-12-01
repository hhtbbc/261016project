"""One-shot V70 validation runs using the validated V68 supervisor."""
from produce_events_v68 import (
    H, ROOT, V37, V62, V64, SEED,
    annual, at, env, execute, execution_lock, load, pin, prepare,
    read_csv, require, sha, write_once, OUT as V68,
)
from check_external_evidence_v55 import check
import subprocess
import sys

BASE='4497c10556d05a20d4984f7fa8f6b4ff89e84569'
OUT=ROOT/'experiments/thermosphere_trend_residual_v70'
LOCAL=OUT/'data_local'
EVENTS={'VAL7':('disturbed_20250415T15','2025-04-01','2025-04-24',23,7.667),
        'VAL8':('quiet_20241024T09','2024-10-10','2024-10-27',17,2.)}


def pinned(p):
    require(p.resolve()==p and p.read_bytes()==subprocess.check_output(
        ['git','show',f'{BASE}:{p.relative_to(ROOT)}'],cwd=ROOT),'Frozen '+p.name)
    return p


def main():
    pin(V37)
    require(OUT.resolve()==OUT and LOCAL.resolve()==LOCAL,'Output root')
    LOCAL.chmod(0o700)
    for name in ('run_receipts','prepared_configs'):
        (OUT/name).mkdir()
    write_once(OUT/'execution_authorization.json',dict(events=EVENTS,MPI=4,OMP=1,
        max_production_launches=2,debug_limit=1,training_limit=3,GPU=0,
        production_wall_s=6000,RSS_GiB=4,raw_output_GiB=8,V55=check()['candidates']))
    from prepare_independent_events_v62 import SOURCE
    require(sha(SOURCE)==load(pinned(V62/'gfz_source_manifest.json'))['source_sha256'],'GFZ snapshot')
    kp,solar,_,_=annual()
    c={r['event_id']:r for r in read_csv(pinned(V62/'geomagnetic_event_candidates.csv'))}
    historical=load(pinned(V64/'next_dataset_production_plan.json'))['roles']
    conflicts={r['event'] for g in historical.values() for r in g}
    conflicts.update(load(pinned(V64/'event_exposure_registry.json')))
    conflicts.update(('disturbed_20250529T00','quiet_20251025T09','disturbed_20251112T00','disturbed_20240416T18','quiet_20240527T15'))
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
            require(len(plan['cutoffs'])=={'VAL7':12,'VAL8':3}[tag],'Cutoff identity')
            prepared[tag]=prepare(tag,EVENTS[tag],plan,r,kp,solar,out=OUT,private=LOCAL,
                                   role='MODEL_SELECTION_VALIDATION_FRESH_V70')
        except (ValueError,KeyError,OSError) as e:
            write_once(OUT/f'{tag}_preflight_failure.json',dict(error=str(e),launches=0))
    write_once(OUT/'validation_event_registry.json',dict(
        prepared=list(prepared), prior_roles=sorted(conflicts), seed='mareqx smax seasonal proxy',
        spinup='14 days is a screen, convergence is unproven'))
    execute_prepared(prepared,solar,kp)


def execute_prepared(prepared,solar,kp, prior=()):
    import produce_events_v68 as runtime
    from dataclasses import replace
    debug=load(ROOT/'experiments/thermosphere_val4_zpot_mag_trace_v70/debug_run_receipt.json')
    require(debug['cleanup'],'Debug process tree not clean')
    original=runtime.supervise
    used_wall=float(debug['wall_s'])+sum(r['elapsed_s'] for r in prior)
    used_disk=int(debug['bytes'])+sum(r['total_workdir_bytes'] for r in prior)

    def limited(argv,cwd,limits,**kwargs):
        nonlocal used_wall, used_disk
        t=min(5990,15000-used_wall-10)
        space=min(8*2**30,16*2**30-used_disk)
        require(t>0 and space>0,'Remaining cumulative budget')
        limits=replace(limits, wall_s=t,total_output_bytes=space)
        receipt=original(argv,cwd,limits,**kwargs)
        used_wall+=receipt['elapsed_s']
        used_disk+=sum(f.stat().st_size for f in cwd.rglob('*') if f.is_file())
        require(receipt['cleanup_verified'],'Production tree not clean')
        return receipt

    runtime.supervise=limited
    with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
        for tag,job in prepared.items():
            require(not (OUT/'run_receipts'/f'{tag}_claim.json').exists(),'A launch is already claimed')
            try:
                execute(tag,job,OUT,LOCAL,SEED,(80,0,0),'MODEL_SELECTION_VALIDATION_FRESH_V70',solar,kp)
            except (OSError,ValueError) as e:
                print('ENGINEERING_FAIL',tag,repr(e),flush=True)
                break


def recover_val7_then_val8():
    from produce_events_v68 import engineering, inspect
    from prepare_independent_events_v62 import SOURCE

    pin(V37)
    require(LOCAL.resolve()==LOCAL and LOCAL.stat().st_uid==0,'Private custody path')
    require(sha(SOURCE)==load(pinned(V62/'gfz_source_manifest.json'))['source_sha256'],'GFZ snapshot')
    kp,solar,_,_=annual()
    claimed=OUT/'run_receipts'
    tag='VAL7'
    run=LOCAL/'val7'
    with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
        claim=load(claimed/f'{tag}_claim.json')
        failure=load(claimed/f'{tag}_failure.json')
        require(failure['run_id']==claim['run_id'] and failure['error']=="ValueError('Custody modes')"
                and not (OUT/f'{tag}_run_receipt.json').exists() and run.resolve()==run,
                'Recovery only for completed VAL7 custody metadata')
        status=load(run/'status.json')
        require(status['returncode']==0 and status['cleanup_verified'] and run.stat().st_mode&0o777==0o500,
                'Sealed run with direct verified process exit')
        LOCAL.chmod(0o700)
        config=load(OUT/'prepared_configs'/tag/'preflight.json')
        plan,proof=config['plan'],config['proof']
        role=plan['Training_role']
        receipt=engineering(run,plan,proof,claim['run_id'],status,source_clock=(80,0,0),role=role)
        anchors,errors=inspect(receipt,plan,solar,kp,private=LOCAL)
        receipt.update(event_id=plan['event_id'],runtime_GPI_max_abs=errors,forcing=config['driver'],
                       independent_position_count=len(anchors),recover_custody_mode=True)
        full=claimed/f'{tag}_full.json'
        write_once(full,receipt)
        summary={k:v for k,v in receipt.items() if k not in ('files','time_index','command')}
        summary.update(volumes=len(receipt['files']),hours=len(anchors),full_receipt_SHA256=sha(full))
        write_once(OUT/f'{tag}_run_receipt.json',summary)
        write_once(OUT/'VAL7_custody_recovery.json',dict(run_id=claim['run_id'],new_integrations=0,
            previous_parent_mode='0755',corrected_parent_mode='0700',
            original_volumes_mode='0400',earlier_failure_SHA256=sha(claimed/f'{tag}_failure.json'),
            role=role,DEN_decoded=0,independent_EACCES=True))
    config=load(OUT/'prepared_configs/VAL8/preflight.json')
    plan,proof=config['plan'],config['proof']
    deck=OUT/'prepared_configs/VAL8/input.inp'
    gpi=LOCAL/'forcing_VAL8/gpi.nc'
    require(plan['event_id']==EVENTS['VAL8'][0] and plan['steps_60s']==24480
            and plan['Training_role']==role and not (LOCAL/'val8').exists(),'VAL8 unconsumed authorization')
    execute_prepared({'VAL8':(LOCAL/'val8',plan,proof,deck,gpi,config['driver'])},solar,kp,(receipt,))


if __name__=='__main__':
    if sys.argv[1:]==['--recover-val7-then-val8']:
        recover_val7_then_val8()
    else:
        main()
