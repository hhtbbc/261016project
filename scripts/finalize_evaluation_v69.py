"""Finalize locked V69 scoring after JSON serialization stopped the original runner.

All scientific inputs come from already-created immutable caches and metrics.
No NetCDF, training, or extrapolation is performed.
"""
import hashlib
import os
import time
import resource
from collections import defaultdict

import numpy as np

from produce_events_v69 import OUT, ROOT, LOCAL, load, pinned, require, sha, write_once
from run_native_density_baselines_v59 import read_csv, SHAPE
from evaluate_aligned_v69 import METHODS, BASELINES, LEADS, REGIONS, SEEDS

WORK=LOCAL/'isolated_validation'


def ratio_reconstruction(y,p,weight):
    good=np.isfinite(y)&(y>0)&np.isfinite(p)&(p>0)
    require(good.all(),'Frozen forecast coverage not complete')
    w=np.broadcast_to(weight,y.shape)
    d=p-y
    den=w.sum()
    return dict(log_rmse=np.sqrt(np.sum(w*np.log(p/y)**2)/den),
                relative_rmse=np.sqrt(np.sum(w*(d/y)**2)/den),
                rmse=np.sqrt(np.sum(w*d*d)/den),mae=np.sum(w*abs(d))/den,
                bias=np.sum(w*d)/den,log_bias=np.sum(w*np.log(p/y))/den)


def finish():
    start=time.monotonic()
    os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:4]))
    verification=OUT/'independent_validation_verification.json'
    require(not verification.exists() and not (OUT/'scientific_decision.json').exists(),'One finalization')
    protocol=load(OUT/'frozen_evaluation_protocol.json')
    evaluator=ROOT/'scripts/evaluate_aligned_v69.py'
    require(sha(evaluator)==protocol['evaluator_SHA256'] and protocol['region_limit']==.05,'Evaluation unchanged')
    lock=OUT/'prediction_lock.json'
    lock_hash=sha(lock)
    auth=load(OUT/'evaluation_authorization_receipt.json')
    require(auth['lock_SHA256']==lock_hash and auth['future_labels_read_before_lock']==0,'Conditional scoring')
    pre=load(lock)
    for fn,h in pre['manifest_SHA256'].items():
        require(sha(OUT/fn)==h,'Forecast lock asset '+fn)
    for fn,h in pre['cutoff_locks'].items():
        require(sha(WORK/fn)==h,'Cutoff lock '+fn)
    idx=read_csv(OUT/'target_extraction_manifest.csv')
    expected=read_csv(OUT/'validation_target_index.csv')
    require(len(idx)==len(expected)==auth['permitted_fields']==27
            and {r['record_id'] for r in idx}=={r['record_id'] for r in expected},'Target scope')
    methods=tuple(protocol['methods'])
    require(methods==METHODS and pre['fields']==len(methods)*len(idx)==324,'Prediction method order')
    grid=load(pinned(ROOT/'experiments/thermosphere_multi_event_training_dataset_v65/data_quality_report.json'))['coordinates']['lat']
    weight=np.cos(np.deg2rad(grid))[None,None,:,None]
    pred={(r['record_id'],r['method']):r for r in read_csv(OUT/'prediction_manifest.csv')}
    yt,yp=WORK/'targets.bin',WORK/'forecasts.bin'
    require(all(p.resolve()==p and p.stat().st_mode&0o777==0o444 for p in (yt,yp)),'Locked cached arrays')
    y=np.memmap(yt,mode='r',dtype='<f8',shape=(len(idx),*SHAPE))
    p=np.memmap(yp,mode='r',dtype='<f8',shape=(len(methods),len(idx),*SHAPE))
    for j,t in enumerate(idx):
        require(hashlib.sha256(y[j]).hexdigest()==t['converted_slice_SHA256'],'Original scored target cache')
        for i,m in enumerate(methods):
            r=pred[t['record_id'],m]
            require(hashlib.sha256(p[i,j]).hexdigest()==r['SHA256']==sha(WORK/r['file']),'Immutable forecast')
    tables=[OUT/f'{s}_metrics.csv' for s in ('global','regional','layer')]
    full={}
    for f in tables:
        for r in read_csv(f):
            if r['group_key']=='event_id' and r['mask']=='common':
                full[r['group'],int(r['lead']),r['domain'],r['method']]=r
    paired=defaultdict(list)
    rows=read_csv(OUT/'paired_seed_comparison.csv')
    for r in rows:
        paired[r['event'],int(r['lead'])].append(r)
    admission={}
    recomputed=0
    for e in sorted({r['event_id'] for r in idx}):
        for h in LEADS:
            j=[k for k,r in enumerate(idx) if r['event_id']==e and int(r['lead_hours'])==h]
            for i,m in enumerate(methods):
                expected=full[e,h,'global',m]
                actual=ratio_reconstruction(y[j],p[i,j],weight)
                for n,v in actual.items():
                    require(np.isclose(v,float(expected[n]),rtol=1e-10,atol=1e-14),'Independent global '+n)
                    recomputed+=1
            if h!=1:
                continue
            r=paired[e,h]
            require(sorted(int(q['seed']) for q in r)==list(SEEDS),'Exactly three pairs')
            a,b=[float(np.mean([float(q[key]) for q in r])) for key in ('aligned','raw')]
            base=min(float(full[e,h,'global',m]['log_rmse']) for m in BASELINES)
            regions={}
            for n in REGIONS[1:]:
                al,raw=[np.mean([float(full[e,h,n,f'{k}_{s}']['log_rmse']) for s in SEEDS])
                        for k in ('ALIGNED','RAW')]
                regions[n]=float(al/raw-1)
            admission[e]=dict(aligned_beats_raw=a<b,aligned_beats_baselines=a<base,
                      improving_seeds=sum(float(q['pct_change'])<0 for q in r),
                      region_change=regions,regions_pass=all(x<=.05 for x in regions.values()))
    eligible=(len(admission)==2 and all(x['aligned_beats_raw'] and x['aligned_beats_baselines'] and
                           x['improving_seeds']>=2 and x['regions_pass'] for x in admission.values()))
    energy=read_csv(OUT/'residual_energy_decomposition.csv')
    err=max(abs(float(r['gain'])-float(r['twice_cross'])+float(r['energy'])) for r in energy)
    require(err<2e-15,'Independent residual identity')
    write_once(OUT/'scientific_decision.json',dict(candidate_pass=eligible,pass_details=admission,
                  gate='BOTH_EVENT_PLUS_1_REQUIRED',final_test_authorized=False))
    write_once(OUT/'event_exposure_registry.json',{e:'MODEL_SELECTION_VALIDATION_EXPOSED' for e in admission})
    write_once(verification,dict(global_numbers_recomputed=recomputed,energy_rows=len(energy),
       max_energy_formula_difference=err,methods=len(methods),prediction_fields=pre['fields'],
       prediction_values=int(p.size),comparison_targets=len(idx),overlap_histories=auth['overlap_histories'],
       Swarm_reads=0,additional_Den_file_decodes=0,frozen_prediction_lock_SHA256=lock_hash,
       scientific_thresholds_unchanged=True,post_score_issue='Original serializer rejected NumPy bool; recovered from locked caches.',
       elapsed_s=time.monotonic()-start,peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    print('V69_VALIDATION_SCORED_AND_VERIFIED',flush=True)


if __name__=='__main__':
    finish()
