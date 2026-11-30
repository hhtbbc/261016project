"""Four authorized one-shot supervised runs. Engineering checks decode no DEN."""
import os
import subprocess
import sys
from datetime import timedelta,timezone
from pathlib import Path
from uuid import uuid4

from run_training_events_v65 import (
    ROOT,V62,V37,V64,SEED,ELF,SEED_SHA,ELF_SHA,annual,available,at,env,pin,
    prepare,seed_policy,execution_lock,engineering,inspect,seal,load,now,sha,
    require,write_once,model_argv,supervise,Limits,G,utc,read_csv,forcing,
)
from run_summer_2021_v67 import OUT as A67, PLAN, GFZ, V51, SOURCE_SHA, ARMS
from run_native_density_baselines_v59 import table
from check_external_evidence_v55 import check

BASE='56d2ec5e783eca2996466c5d68f8a43a900ac91f'
OUT=ROOT/'experiments/thermosphere_conservative_residual_v68'
SUMMER=ROOT/'experiments/thermosphere_summer_2021_driver_sensitivity_v68'
LOCAL=OUT/'data_local'
BLOCAL=SUMMER/'data_local'
B_FILE=GFZ/'data_local/B_adjacent_observed_days_HINDCAST_RESEARCH_FILL.nc'
B_SHA='d0b4536cbd2bae12883a1344ace731c1361720431e45c9a6a2604cdc6fe650a6'
EVENTS={
 'S1':('disturbed_20250529T00','2025-05-15','2025-06-07',23,7.667),
 'VAL3':('quiet_20251025T09','2025-10-11','2025-10-28',17,2.0),
 'VAL4':('disturbed_20251112T00','2025-10-29','2025-11-16',18,8.667),
}
CORE=(('2025-05-29T00:00:00Z','2025-06-04T18:00:00Z',13),
      ('2025-10-25T09:00:00Z','2025-10-27T21:00:00Z',4),
      ('2025-11-12T00:00:00Z','2025-11-13T09:00:00Z',2))
H=timedelta(hours=1)


def pinned(p):
    require(p.resolve()==p and p.read_bytes()==subprocess.check_output(
       ['git','show',f'{BASE}:{p.relative_to(ROOT)}'],cwd=ROOT),'Frozen input '+p.name)
    return p


def check_roles(candidates):
    old=load(pinned(V64/'next_dataset_production_plan.json'))['roles']
    exposure=load(pinned(ROOT/'experiments/thermosphere_matched_validation_v67/event_exposure_registry.json'))
    pilot=load(pinned(V64/'event_exposure_registry.json'))
    require(set(exposure)=={x['event'] for x in old['MODEL_SELECTION_VALIDATION']},'Historical VAL exposure')
    occupied=[x['event'] for group in old.values() for x in group]+list(pilot)
    new=[x[0] for x in EVENTS.values()]
    require(not set(occupied)&set(new),'Role collision')
    v37dates={'2021-06-21','2022-06-21','2021-12-21','2022-12-21'}
    for name in new:
        a=candidates[name]
        for day in v37dates:
            require(not a['model_start'][:10]<=day<=a['model_end'][:10],'V37 date conflict')
        for other in occupied+new:
            if other==name:
                continue
            b=candidates[other]
            require(a['model_end']<=b['model_start'] or b['model_end']<=a['model_start'],
                    'Integration overlap '+name+' '+other)
            lo,hi=sorted((a,b),key=lambda x:x['buffer_start'])
            require(at(hi['buffer_start'])-at(lo['buffer_end_exclusive'])>=72*H,'Event support conflict')
    return dict(D4=old['TRAIN'],D5_added=new[:1],fresh_validation=new[1:],
                exposed_validation=exposure,pilot=pilot,held_final=old['LOCKED_INDEPENDENT_TEST'],
                physics_only='A2/B2, no reuse for AI')


def event_preflight(kp,solar,candidates):
    result={}
    for (tag,identity),(start,end,count) in zip(EVENTS.items(),CORE):
        event=identity[0]
        r=candidates[event]
        require((r['core_start'],r['core_end_exclusive'],int(r['cutoff_count']))==(start,end,count),
                'Core vs preregistration')
        plan=dict(event=event,start=r['model_start'],end=r['model_end'],cutoffs=r['prediction_cutoffs'].split(';'),
                  core_start=start,core_end_exclusive=end,support_start=r['buffer_start'],
                  support_end=r['buffer_end_exclusive'])
        role='TRAIN' if tag=='S1' else 'MODEL_SELECTION_VALIDATION_FRESH_V68'
        result[tag]=prepare(tag,identity,plan,r,kp,solar,out=OUT,private=LOCAL,role=role)
    return result


def summer_preflight(kp,solar):
    arm=load(pinned(A67/'summer_run_receipts.json'))['A2']
    require(arm['run_id']=='a98db603cad34ecfb123611b10f29b6c' and arm['engineering']=='PASS'
            and B_FILE.resolve()==B_FILE and sha(B_FILE)==B_SHA,'A2 or B candidate identity')
    old=ROOT/arm['directory']
    require(old.resolve()==old and sha(old/'input.inp')==arm['input_SHA256']['input.inp'],'A2 runtime deck')
    seed=V51/ARMS['A2'][1]
    clock,seed_sha=ARMS['A2'][2:]
    require(seed.resolve()==seed and sha(seed)==seed_sha==arm['input_SHA256']['seed.nc']
            and sha(ELF)==arm['model_SHA256']==ELF_SHA,'A2 seed or model identity')
    runs=BLOCAL/'b2'
    require(runs.resolve()==runs and len(os.fsencode(runs/'seed.nc'))<120,'Fortran SOURCE')
    bd=SUMMER/'B2_input.inp'
    bd.write_bytes((old/'input.inp').read_bytes())
    gp=BLOCAL/'gpi.nc'
    gp.write_bytes(B_FILE.read_bytes())
    gp.chmod(0o400)
    fills={at(t).replace(tzinfo=timezone.utc):f for t,f in
           [('2021-05-09T00:00:00Z',76.2),('2021-06-16T00:00:00Z',80.25)]}
    require(not fills.keys()&solar.keys(),'Original observed missing identity')
    filled=solar|fills
    d=forcing(BLOCAL,PLAN,kp,filled)
    p=dict(executable={'path':str(ELF.relative_to(ROOT)),'SHA256':ELF_SHA},
           mpirun={'path':'.envs/tiegcm/bin/mpirun'},input={'SHA256':sha(bd)},
           seed_sha256=seed_sha,gpi_sha256=B_SHA)
    write_once(SUMMER/'execution_authorization.json',dict(authorized='V68 one B2 only',
               A2=arm['run_id'],initial_clock=clock,seed_SHA256=seed_sha,A2_B2_deck_byte_identical=True,
               note='A2 descriptive LABEL intentionally retained for identical deck bytes. Runtime substitute is gpi.nc.',
               GPI_SHA256=B_SHA,original_GFZ_SHA256=SOURCE_SHA,monthly_model=PLAN,
               fills={t.date().isoformat():v for t,v in fills.items()},V37_modified=False,GFZ_official_revision=False))
    return (runs,PLAN | {'event_id':'summer2021_B2_driver_only'},p,bd,gp,d),seed,clock,filled


def execute(tag,bundle,root,private,seed,clock,role,solar,kp):
    run,plan,p,deck,gpi,driver=bundle
    avail=available(p)
    for path,h in [(deck,p['input']['SHA256']),(seed,p['seed_sha256']),
                   (gpi,p['gpi_sha256']),(ELF,p['executable']['SHA256'])]:
        require(sha(path)==h,'Staged asset changed')
    rid=uuid4().hex
    write_once(root/'run_receipts'/f'{tag}_claim.json',dict(run_id=rid,event_id=plan['event_id'],
               launch_limit=1,automatic_retry=False,resource=avail,UTC=now()))
    run.mkdir(mode=0o700)
    t0=now()
    print('START',tag,rid,t0,flush=True)
    try:
        mask=os.umask(0o077)
        try:
            st=supervise(model_argv(p,rid),run,Limits(5990,4*G,20*G,8*G,256*2**20,
                         sample_s=.2,term_grace_s=1,total_output_bytes=8*G),
                         env=env.runtime_environment(),total_dir=run,
                         input_files={'seed.nc':seed.read_bytes(),'input.inp':deck.read_bytes(),'gpi.nc':gpi.read_bytes()})
        finally:
            os.umask(mask)
        end=now()
        receipt=engineering(run,plan,p,rid,st,source_clock=clock,role=role)
        seal(run)
        anchors,errors=inspect(receipt,plan,solar,kp,private=private)
        receipt.update(launch_UTC=t0,exit_UTC=end,runtime_GPI_max_abs=errors,forcing=driver,
                       event_id=plan['event_id'],independent_position_count=len(anchors))
        write_once(root/'run_receipts'/f'{tag}_full.json',receipt)
        summary={k:v for k,v in receipt.items() if k not in ('files','time_index','command')}
        summary.update(volumes=len(receipt['files']),hours=len(anchors),
                       full_receipt_SHA256=sha(root/'run_receipts'/f'{tag}_full.json'))
        write_once(root/f'{tag}_run_receipt.json',summary)
        if tag=='B2':
            table(root/'B2_native_output_inventory.csv',receipt['files'])
            table(root/'B2_native_time_index.csv',list(anchors.values()))
        print('ENGINEERING_PASS',tag,rid,receipt['elapsed_s'],flush=True)
        return receipt
    except BaseException as e:
        write_once(root/'run_receipts'/f'{tag}_failure.json',dict(run_id=rid,error=repr(e),retry=False))
        seal(run)
        raise


def main():
    require(OUT.resolve()==OUT and SUMMER.resolve()==SUMMER and not OUT.exists() and not SUMMER.exists()
            and os.geteuid()==0 and Path(sys.executable)==ROOT/'.venv310/bin/python','One-shot scope')
    pin(V37)
    c={r['event_id']:r for r in read_csv(pinned(V62/'geomagnetic_event_candidates.csv'))}
    g=load(pinned(V62/'gfz_source_manifest.json'))
    require(sha(ROOT/g['stored_path'])==SOURCE_SHA,'GFZ snapshot')
    kp,solar,_,_=annual()
    seed=seed_policy()
    # The tide file paths are inherited from V51/V65; use the frozen digests as well.
    tide=load(pinned(ROOT/'experiments/thermosphere_autumn_mareqx_config_v23/scientific_asset_manifest.json'))
    for name in ('gswm_diurn_5.0d_99km.nc','gswm_semi_5.0d_99km.nc'):
        p=ROOT/'data/raw/tiegcm2_support'/name
        require(sha(p)==tide[str(p.relative_to(ROOT))],'Tide asset identity')
    with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
        for root,private in ((OUT,LOCAL),(SUMMER,BLOCAL)):
            root.mkdir()
            private.mkdir(mode=0o700)
            (root/'run_receipts').mkdir()
        (OUT/'prepared_configs').mkdir()
        write_once(OUT/'execution_authorization.json',dict(events=EVENTS,max_model_launches=4,max_training_arms=10,
                   steps_per_training_arm=200,GPU=0,MPI=4,OMP=1,wall_s=6000,output_GiB=8,RSS_GiB=4,
                   cumulative_wall_s=24000,cumulative_output_GiB=32,V55=check()['candidates']))
        try:
            roles=check_roles(c)
            write_once(OUT/'event_role_registry.json',roles)
            write_once(OUT/'seed_policy.json',seed)
            ai=event_preflight(kp,solar,c)
        except (ValueError,KeyError,OSError) as e:
            write_once(OUT/'preflight_blocker.json',dict(error=str(e),actual_launches=0))
            ai={}
        try:
            b,seed_b,clock_b,solar_b=summer_preflight(kp,solar)
        except (ValueError,KeyError,OSError) as e:
            write_once(SUMMER/'preflight_blocker.json',dict(error=str(e),actual_launches=0))
            b=None
        total_wall=total_bytes=0
        jobs=[(tag,run,OUT,LOCAL,SEED,(80,0,0),'TRAIN' if tag=='S1' else 'MODEL_SELECTION_VALIDATION_FRESH_V68',solar)
              for tag,run in ai.items()]
        if b:
            jobs.append(('B2',b,SUMMER,BLOCAL,seed_b,clock_b,'PHYSICS_SENSITIVITY_ONLY',solar_b))
        for tag,run,root,private,seed_file,clock,role,signal in jobs:
            require(total_wall+6000<=24000 and total_bytes+8*G<=32*G,'Cumulative budget reserve')
            r=execute(tag,run,root,private,seed_file,clock,role,signal,kp)
            total_wall+=r['elapsed_s']
            total_bytes+=r['total_workdir_bytes']
        print('PHYSICS_QUEUE_DONE',flush=True)


if __name__=='__main__':
    main()
