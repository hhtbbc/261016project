"""V70 isolated forecasts and conditional trend residual evaluation."""
import hashlib
import os
import resource
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from evaluate_matched_validation_v67 import (score,self_test,read_target,extract,key,stage,sync,save)
from run_native_density_baselines_v59 import need,read_csv,readonly,seal,table,worker,SHAPE
from produce_events_v68 import utc
from produce_events_v70 import OUT,LOCAL,ROOT,EVENTS,H,at,load,sha,require,pinned,write_once
from train_trend_v70 import V69, WORK as TRAIN, LEADS, SEEDS, validate_alignment, trend
from train_aligned_v69 import WORK as PRIOR_TRAIN

V66=ROOT/'experiments/thermosphere_matched_residual_training_v66'
V67=ROOT/'experiments/thermosphere_matched_validation_v67'
WORK=LOCAL/'isolated_validation'
BASELINES=('Persistence','LogLinear','LocalTimePersistence','DailyPersistence','LT-AlignedDampedTrend')
METHODS=BASELINES+tuple(f'{arm}_{seed}' for arm in ('ALIGNED','TREND') for seed in SEEDS)
REGIONS=('global','north_polar','south_polar','low_density','ilev_00','ilev_28')


def scope(tags):
    result={}
    targets={}
    summary={}
    all_rows=[]
    for tag in tags:
        p=OUT/'run_receipts'/f'{tag}_full.json'
        r=load(p)
        ref=load(OUT/f'{tag}_run_receipt.json')
        plan=load(OUT/'prepared_configs'/tag/'preflight.json')['plan']
        need(sha(p)==ref['full_receipt_SHA256'] and r['engineering']=='PASS' and
             r['event_id']==EVENTS[tag][0] and r['independent_science_status']=='MODEL_SELECTION_VALIDATION_FRESH_V70',
             'Validation engineering role')
        summary[tag]=ref
        times={x['UTC']:x for x in r['time_index']}
        vols={x['file']:x for x in r['files']}
        checked={}
        for cut in plan['cutoffs']:
            groups=defaultdict(list)
            for kind,hs in [('history',(-3,-2,-1)),('periodic',LEADS),('target',LEADS)]:
                for h in hs:
                    when=utc(at(cut)+(h-24 if kind=='periodic' else h)*H)
                    row=times[when]
                    v=vols[row['file']]
                    path=ROOT/r['directory']/row['file']
                    need(path.resolve()==path and path.is_file() and path.stat().st_uid==0 and
                         path.stat().st_mode&0o777==0o400 and path.parent.stat().st_mode&0o777==0o500 and
                         path.parent.parent.stat().st_mode&0o777==0o700,'Validation custody')
                    if path not in checked:
                        checked[path]=sha(path)
                    need(checked[path]==v['sha256'] and 0<=int(row['record'])<v['records'] and
                         row['run_id']==r['run_id'],'Validation volume/position')
                    x=row | dict(volume_SHA256=v['sha256'],stage=kind,cutoff_UTC=cut,lead_hours=h,
                                 relative_directory=r['directory'],role=r['independent_science_status'],
                                 record_id=hashlib.sha256(f"{r['run_id']}|{cut}|{kind}|{h}".encode()).hexdigest())
                    groups[kind].append(x)
                    all_rows.append(x)
                    if kind=='target':
                        k=key(x)
                        need(k not in targets,'Duplicate target volume location')
                        targets[k]=x
            result[cut]=groups
    need(len(result)==sum({'VAL7':12,'VAL8':3}[tag] for tag in tags) and
         len(targets)==3*len(result) and len(all_rows)==9*len(result),'Validation sample size')
    for kind in ('history','periodic','target'):
        table(OUT/f'validation_{kind}_index.csv',[x for x in all_rows if x['stage']==kind])
    save(OUT/'validation_run_receipts.json',summary)
    return result,targets


def model_packets():
    r=load(OUT/'training_receipts.json') | {
        k:v for k,v in load(pinned(V69/'training_receipts.json')).items() if k.startswith('ALIGNED_')}
    folders={}
    for tag in METHODS[len(BASELINES):]:
        arm,seed=tag.split('_')
        p,q=(r[f'{kind}_{seed}'] for kind in ('ALIGNED','TREND'))
        need(p.get('updates')==q.get('updates')==200 and
             p['initial_SHA256']==q['initial_SHA256'] and
             p['sequence_SHA256']==q['sequence_SHA256']==sha(pinned(V69/f'sampling_seed{seed}.csv')),
             'Matched seed evidence')
        folders[tag]=(PRIOR_TRAIN if arm=='ALIGNED' else TRAIN)/tag
    packets={}
    for tag,folder in folders.items():
        cp,packet=folder/'checkpoint.pt',folder/'parameter_packet.bin'
        need(cp.resolve()==cp and packet.resolve()==packet and sha(cp)==r[tag]['checkpoint_SHA256']
             and sha(packet)==r[tag]['packet_SHA256'],'Frozen checkpoint identity')
        packets[tag]=packet.read_bytes()
    return packets,{t:r[t] for t in folders}


def build(name,source,flags):
    p=WORK/name
    subprocess.run(['/usr/bin/gcc','-static','-O2','-ffp-contract=off','-Wall','-Wextra','-Werror',
                    *flags,str(ROOT/'scripts'/source),'-lm','-o',str(p)],
                   env={'PATH':'/usr/bin:/bin','TMPDIR':str(WORK)},timeout=45,check=True)
    return p


def metrics(target,p,samples,lat,threshold,methods):
    w=np.cos(np.deg2rad(lat))[None,None,:,None]
    rows,energy=[],[]
    max_error=0.
    latitudes=lat[None,None,:,None]
    for kind in ('event_id','cutoff_UTC'):
        for group in sorted({r[kind] for r in samples}):
            for h in LEADS:
                idx=[i for i,r in enumerate(samples) if r[kind]==group and int(r['lead_hours'])==h]
                print('V70_METRIC_GROUP',kind,group,h,flush=True)
                y,x=target[idx],p[:,idx]
                common=np.all(np.isfinite(x)&(x>0),axis=0)
                regions={'global':True,'north_polar':latitudes>=60,'south_polar':latitudes<=-60,
                         'low_density':y<=threshold[None,:,None,None]}
                regions.update({f'ilev_{i:02}':np.arange(29)[None,:,None,None]==i for i in range(29)})
                for domain,zone in regions.items():
                    stats={}
                    for k,name in enumerate(methods):
                        for mask,valid in [('own',None),('common',common)]:
                            stats[name,mask]=score(y,x[k],w,zone,valid)
                            rows.append(dict(group_key=kind,group=group,lead=h,domain=domain,
                                mask=mask,method=name,**stats[name,mask]))
                    use=(y>0)&np.isfinite(y)&common&zone
                    if not use.any():
                        continue
                    weight=np.broadcast_to(w,y.shape)[use]
                    avg=lambda a:float(np.average(a,weights=weight))

                    for k,name in enumerate(methods):
                        d=np.log(y[use]/x[k][use])
                        logged=stats[name,'common']['log_rmse']
                        need(np.isclose(avg(d*d),logged**2,atol=1e-15,rtol=1e-11),'Independent log metrics')
                        if k<len(BASELINES):
                            continue
                        background=x[4 if name.startswith('TREND_') else 2][use]
                        r=np.log(y[use]/background)
                        err0=avg(r*r)
                        c=np.log(x[k][use]/background)
                        ec,rc=avg(c*c),avg(r*c)
                        gain=err0-avg(d*d)
                        error=abs(gain-2*rc+ec)
                        need(error<2e-15,'Correction energy closing')
                        max_error=max(error,max_error)
                        r0,c0=r-avg(r),c-avg(c)
                        den=(avg(r0*r0)*avg(c0*c0))**.5
                        energy.append(dict(group_key=kind,group=group,lead=h,domain=domain,method=name,
                            background_RMS=err0**.5,correction_RMS=ec**.5,ratio=(ec/err0)**.5 if err0 else None,
                            correlation=avg(r0*c0)/den if den else None,twice_cross=2*rc,energy=ec,gain=gain,
                            improve_fraction=avg(abs(d)<abs(r)),worsen_fraction=avg(abs(d)>abs(r))))
    for name,subset in [('global',[r for r in rows if r['domain']=='global' and r['group_key']=='event_id']),
                        ('cutoff',[r for r in rows if r['domain']=='global' and r['group_key']=='cutoff_UTC']),
                        ('layer',[r for r in rows if r['domain'].startswith('ilev_')]),
                        ('regional',[r for r in rows if r['domain'] not in ('global',) and not r['domain'].startswith('ilev_')])]:
        table(OUT/f'{name}_metrics.csv',subset)
    table(OUT/'residual_energy_decomposition.csv',energy)
    pairs=[]
    admission={}
    for event in sorted({r['event_id'] for r in samples}):
        for h in LEADS:
            match={(r['method'],r['domain']):r for r in rows if r['group']==event and
                   r['lead']==h and r['mask']=='common'}
            def get(method,domain='global'):
                return match[method,domain]['log_rmse']
            best=get('LT-AlignedDampedTrend')
            current=[]
            for seed in SEEDS:
                raw,aligned=f'ALIGNED_{seed}',f'TREND_{seed}'
                if raw not in methods:
                    continue
                a,b=get(raw),get(aligned)
                row=dict(event=event,lead=h,seed=seed,raw=a,aligned=b,
                         pct_change=100*(b/a-1),best_physical=best,pct_vs_physical=100*(b/best-1))
                current.append(row)
                pairs.append(row)
            if h==1 and len(current)==3:
                region={}
                for zone in (*REGIONS[1:4],*(f'ilev_{i:02}' for i in range(29))):
                    r=[get('LT-AlignedDampedTrend',zone)]
                    a=[get(f'TREND_{s}',zone) for s in SEEDS]
                    if all(x is not None for x in r+a):
                        region[zone]=float(np.mean(a)/np.mean(r)-1)
                coverage_pass=all(match[f'TREND_{seed}',zone]['coverage'] is not None and
                                  match[f'TREND_{seed}',zone]['coverage']>=
                                  match['LT-AlignedDampedTrend',zone]['coverage']
                                  for seed in SEEDS for zone in ('global',*region))
                admission[event]=dict(trend_CNN_beats_ALIGNED=bool(np.mean([r['aligned'] for r in current])<
                                      np.mean([r['raw'] for r in current])),
                    trend_CNN_mean=float(np.mean([r['aligned'] for r in current])),
                    trend_baseline=best,
                    trend_CNN_beats_baseline=bool(np.mean([r['aligned'] for r in current])<best),
                    coverage_pass=coverage_pass,
                    improving_seeds=sum(x['pct_vs_physical']<0 for x in current),region_change=region,
                    regions_pass=all(v<=.05 for v in region.values()) and len(region)==32)
    if pairs:
        table(OUT/'paired_seed_comparison.csv',pairs)
        by_event={}
        for h in LEADS:
            for seed in SEEDS:
                rr=[r for r in pairs if r['lead']==h and r['seed']==seed]
                if rr:
                    by_event[f'{h}h_seed{seed}']=dict(event_count=len(rr),raw=float(np.mean([r['raw'] for r in rr])),
                         aligned=float(np.mean([r['aligned'] for r in rr])))
        save(OUT/'macro_metrics.json',by_event)
    macro_gain=(float(np.mean([r['trend_baseline']-r['trend_CNN_mean'] for r in admission.values()]))
                if admission else None)
    ready=len(admission)==2 and macro_gain>0 and all(r['trend_CNN_beats_baseline'] and
             r['coverage_pass'] and r['improving_seeds']>=2 and r['regions_pass'] for r in admission.values())
    save(OUT/'scientific_decision.json',dict(candidate_pass=ready,pass_details=admission,
          event_equal_log_RMSE_gain=macro_gain,
          gate='BOTH_EVENT_PLUS_1_REQUIRED',final_test_authorized=False))
    return len(energy),max_error

def independent_worker_check(x,field,packet,method):
    import torch
    from train_aligned_v69 import TinyDirectCNN
    theta=np.frombuffer(packet,dtype='<f8')
    x0=np.log(x)
    # Independent permutation implementation, including across the periodic seam.
    if method.startswith(('ALIGNED_','TREND_')):
        x0=np.stack([np.roll(x0[j],-delta,axis=-1) for j,delta in enumerate((6,3,0))])
    u,s=(theta[j:j+29].reshape(1,29,1,1) for j in (1027,1056))
    model=TinyDirectCNN().cpu().double().eval()
    idx=0
    with torch.inference_mode():
        for param in model.parameters():
            n=param.numel()
            param.copy_(torch.as_tensor(theta[idx:idx+n].copy()).reshape(param.shape))
            idx+=n
        need(idx==1027,'Independent tensor parameter layout')
        inputs=torch.from_numpy(((x0-u)/s).transpose(1,0,2,3).copy())
        correction=model(inputs,torch.zeros(29,3,36,72,dtype=torch.float64)).numpy().transpose(1,0,2,3)
    lt=np.stack([np.roll(x[2],-3*(h+1),axis=-1) for h in LEADS])
    if method.startswith('TREND_'):
        lt=np.exp(trend(np.log(x)))
    error=float(np.max(np.abs(np.log(field/lt)-correction)))
    need(error<=1e-11,f'Production C and independent Torch inference {method}: {error:.3g}')
    return error


def main():
    started=time.monotonic()
    os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:4]))
    need(WORK.resolve()==WORK and not WORK.exists(),'One-shot validation attempt')
    self_test()
    import json
    json.dumps(dict(gate=bool(np.float64(1)<2),metric=float(np.float64(0))),allow_nan=False)
    validate_alignment()
    tags=tuple(tag for tag in EVENTS if (OUT/f'{tag}_run_receipt.json').is_file())
    need(tags==tuple(EVENTS),'Both production events must pass before prediction')
    synthetic=load(OUT/'synthetic_independent_preflight.json')
    need(synthetic['ordering']==list(METHODS) and synthetic['JSON_roundtrip'] and
         synthetic['baseline_matches_V69_C'],'Synthetic release preflight')
    packets,identity=model_packets()
    save(OUT/'validation_scope_lock.json',dict(approved=tags,
        withheld=[r for r in EVENTS if r not in tags],
        two_event_model_selection_enabled=len(tags)==2))
    groups,targets=scope(tags)
    methods=BASELINES+tuple(t for t in METHODS if t in packets)
    threshold=np.asarray(load(pinned(V67/'frozen_evaluation_protocol.json'))[
                         'low_density_p5_unique_152_TRAIN_target_fields_kg_m3'])
    save(OUT/'frozen_evaluation_protocol.json',dict(methods=methods,region_limit=.05,
                   main='area weighted native-grid log RMSE, per event x lead, no retuning',
                   low_density_P5=threshold.tolist(),reference='V67 TRAIN P5 frozen',
                   kernel_SHA256=sha(ROOT/'scripts/evaluate_locked_events_v64.py'),
                   evaluator_SHA256=sha(Path(__file__)),
                   model_selection='At +1h both events, TREND seed average must beat frozen trend in each event and their equal-weight macro average, at least 2/3 seeds per event, all regions and layers within 5% of trend, complete coverage. Absolute RMSE always reported, descriptive.'))
    save(OUT/'checkpoint_manifest.json',identity)
    WORK.mkdir(mode=0o700)
    workers={'base':build('base','baseline_worker_v69.c',())}
    for n in methods[len(BASELINES):]:
        options=['-DLT_BACKGROUND']
        options.append('-DALIGNED_INPUT')
        if n.startswith('TREND_'):
            options.append('-DTREND_BACKGROUND')
        workers[n]=build(n,'trend_worker_v70.c',options)
    need(tuple(workers)[1:]==methods[len(BASELINES):]==tuple(packets),'Worker/packet ordering')
    save(OUT/'worker_SHA256.json',{n:sha(p) for n,p in workers.items()})
    sentinel=WORK/'future.csv'
    sentinel.write_bytes(b'synthetic future')
    pattern=np.broadcast_to(np.exp(.2*np.cos(np.arange(72)*2*np.pi/72)),(3,*SHAPE)).copy()
    t=next(iter(targets.values()))
    native=ROOT/t['relative_directory']/t['file']
    probes={}
    for name,b in workers.items():
        d=WORK/f'probe_{name}'
        stage(d,{'anchors.txt':pattern,'daily.bin':pattern},packets.get(name))
        d.chmod(0o755)
        (d/'escape').symlink_to(sentinel)
        d.chmod(0o555)
        denied=worker(b,d,sentinel,native,WORK/'cut_00_base/anchors.txt').decode().splitlines()
        raw=worker(b,d)
        sentinel.write_bytes(b'synthetic future poison')
        need(len(denied)==12 and raw==worker(b,d),'Poison or unauthorized path')
        if name=='base':
            for i,h in enumerate(LEADS):
                q=np.frombuffer(raw,dtype='<f8').reshape(5,3,*SHAPE)[2,i]
                need(np.array_equal(q,np.take(pattern[2],(np.arange(72)+3*(h+1))%72,axis=-1)),
                     'Periodic seam or eastward sign')
        sentinel.write_bytes(b'synthetic future')
        probes[name]=dict(denials=denied,synthetic_poison_invariant=True)
    import torch
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    checks={}
    access=[]
    overlap=[]
    coordinates={}
    locks={}
    predictions=[]
    for i,cut in enumerate(sorted(groups)):
        group=groups[cut]
        bundles={}
        for kind in ('history','periodic'):
            x=[]
            for r in group[kind]:
                early=targets.get(key(r))
                if early:
                    prev=early['cutoff_UTC']
                    need(kind=='periodic' and prev<cut and prev in locks and sha(locks[prev][0])==locks[prev][1],
                         'Target collision before prior predictions were locked')
                    overlap.append(dict(cutoff=cut,older_cutoff=prev,UTC=r['UTC'],prior_sha=locks[prev][1],
                                         purpose='authorized later DailyPersistence history only'))
                value,receipt=extract(r,ROOT/r['relative_directory']/r['file'],coordinates)
                x.append(value)
                access.append(r | receipt | dict(sequence=len(access)+1,earlier_target_overlap=bool(early)))
            bundles[kind]=np.stack(x)
        x,daily=bundles.values()
        parts=[]
        for name,b in workers.items():
            d=WORK/f'cut_{i:02}_{name}'
            files={'anchors.txt':x}
            if name=='base':
                files['daily.bin']=daily
            stage(d,files,packets.get(name))
            if i==1:
                denied=worker(b,d,sentinel,native,WORK/'cut_00_base/anchors.txt').decode().splitlines()
                need(len(denied)==12,'Existing sibling access')
                probes[name]['real_sibling_test']=denied
            parts.append(worker(b,d))
        f=np.frombuffer(b''.join(parts),dtype='<f8').reshape(len(methods),3,*SHAPE)
        for j,h in enumerate(LEADS):
            need(np.array_equal(f[0,j],x[2]) and np.array_equal(f[3,j],daily[j]) and
                 np.array_equal(f[2,j],np.take(x[2],(np.arange(72)+3*(h+1))%72,axis=-1)) and
                 np.allclose(f[1,j],np.exp(np.log(x[2])+(h+1)*(np.log(x[2])-np.log(x[1]))),rtol=7e-14,atol=0),
                 'Baseline formula audit')
            b=-3*np.expm1(-(h+1)/3)
            z=np.log(x[2])
            expected=np.exp(np.roll(z+b*(z-np.roll(np.log(x[1]),-3,axis=-1)),-3*(h+1),axis=-1))
            need(np.allclose(expected,f[4,j],atol=0,rtol=7e-14),'Independent damped trend')
        if i==0:
            for m in packets:
                checks[m]=independent_worker_check(x,f[methods.index(m)],packets[m],m)
        local_rows=[]
        for j,r in enumerate(group['target']):
            for name,a in zip(methods,f[:,j]):
                need(np.all(np.isfinite(a)&(a>0)),'Nonpositive or nonfinite forecast')
                file=f'{r["record_id"]}_{name}.bin'
                payload=a.tobytes()
                fd=seal(payload)
                try:
                    h=readonly(WORK/file,os.pread(fd,len(payload),0))
                    with (WORK/file).open('rb') as p:os.fsync(p.fileno())
                finally:
                    os.close(fd)
                local_rows.append(dict(record_id=r['record_id'],method=name,cutoff_UTC=cut,
                        run_id=r['run_id'],UTC=r['UTC'],lead_hours=r['lead_hours'],file=file,SHA256=h))
        path=WORK/f'cut_{i:02}_lock.json'
        checksum=save(path,dict(cutoff=cut,predictions=local_rows,history_through=len(access)))
        with path.open('rb') as p:os.fsync(p.fileno())
        sync(WORK)
        locks[cut]=(path,checksum)
        predictions.extend(local_rows)
        print('V70_CUTOFF_LOCKED',cut,len(local_rows),flush=True)
    need(len(predictions)==len(targets)*len(methods) and len(access)==len(targets)*2 and len(locks)==len(groups),'Staged forecast count')
    save(OUT/'independent_forecast_preflight.json',dict(C_vs_PyTorch_max_abs_log=checks,
        periodic_baselines_independently_checked=True,prior_to_target_release=True))
    save(OUT/'isolation_probe_results.json',probes)
    save(OUT/'temporal_overlap_audit.json',dict(overlaps=overlap,target_reads_before_lock=0))
    save(OUT/'history_extraction_receipts.json',access)
    table(OUT/'prediction_manifest.csv',predictions)
    included=('prediction_manifest.csv','checkpoint_manifest.json','frozen_evaluation_protocol.json',
              'isolation_probe_results.json','temporal_overlap_audit.json','history_extraction_receipts.json',
              'validation_scope_lock.json','validation_target_index.csv','independent_forecast_preflight.json',
              'worker_SHA256.json','synthetic_independent_preflight.json')
    lock=save(OUT/'prediction_lock.json',dict(manifest_SHA256={n:sha(OUT/n) for n in included},
             cutoff_locks={p.name:h for p,h in locks.values()},fields=len(predictions)))
    lookup={(r['record_id'],r['method']):r for r in read_csv(OUT/'prediction_manifest.csv')}
    sequence=sorted(targets.values(),key=lambda r:(r['cutoff_UTC'],r['lead_hours']))
    need(set(lookup)=={(t['record_id'],m) for t in sequence for m in methods} and
         all(sha(p)==h for p,h in locks.values()) and sha(OUT/'prediction_lock.json')==lock,'Locked scope')
    need(all(sha(OUT/n)==h for n,h in load(OUT/'prediction_lock.json')['manifest_SHA256'].items()),
         'Forecast bundle changed')
    preds=[]
    need(len(sequence)==45 and len(methods)==11 and len(overlap)==33,'Release scope/count')
    for name in methods:
        values=[]
        for r in sequence:
            f=lookup[r['record_id'],name]
            p=WORK/f['file']
            need(p.resolve()==p and p.stat().st_mode&0o777==0o444 and sha(p)==f['SHA256'] and
                 f['run_id']==r['run_id'] and f['UTC']==r['UTC'] and f['cutoff_UTC']==r['cutoff_UTC'],
                 'Prediction identity before release')
            values.append(np.fromfile(p,dtype='<f8').reshape(SHAPE))
        preds.append(values)
    volumes={(ROOT/r['relative_directory']/r['file'],r['volume_SHA256']) for r in sequence}
    need(all(path.resolve()==path and sha(path)==digest for path,digest in volumes),
         'Native target volume identity before release')
    protocol=load(OUT/'frozen_evaluation_protocol.json')
    need(protocol['evaluator_SHA256']==sha(Path(__file__)) and
         protocol['kernel_SHA256']==sha(ROOT/'scripts/evaluate_locked_events_v64.py'),
         'Evaluation code identity before release')
    save(OUT/'evaluation_authorization_receipt.json',dict(conditional=True,lock_SHA256=lock,
                  exact_TARGET_SHA256=sha(OUT/'validation_target_index.csv'),permitted_fields=len(targets),
                  histories=len(access),overlap_histories=len(overlap),future_labels_read_before_lock=0))
    save(OUT/'event_exposure_registry.json',{r['event_id']:'MODEL_SELECTION_VALIDATION_EXPOSED'
                                            for r in sequence})
    target=[read_target(r,coordinates) for r in sequence]
    print('V70_EXACT_TARGETS_EXTRACTED',len(target),flush=True)
    table(OUT/'target_extraction_manifest.csv',[r for _,r in target])
    y=np.stack([v for v,_ in target])
    p=np.array(preds)
    readonly(WORK/'targets.bin',y.tobytes())
    readonly(WORK/'forecasts.bin',p.tobytes())
    n,err=metrics(y,p,sequence,coordinates['lat'],threshold,methods)
    save(OUT/'independent_validation_verification.json',dict(global_recomputed=len(tags)*len(LEADS)*len(methods),
         energy_rows=n,max_energy_formula_difference=err,methods=len(methods),prediction_fields=len(predictions),
         prediction_values=int(p.size),comparison_targets=len(targets),overlap_histories=len(overlap),Swarm_reads=0,
         training_during_evaluation=0,frozen_prediction_lock_SHA256=lock,elapsed_s=time.monotonic()-started,
         peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    print('V70_VALIDATION_SCORED',flush=True)


def run_supervised():
    from runtime.supervisor import Limits, supervise
    directory=LOCAL/'evaluation_supervision'
    need(directory.resolve()==directory and not directory.exists(),'Single evaluation supervisor')
    need(all((OUT/f'{tag}_run_receipt.json').is_file() for tag in EVENTS),'Both production events required')
    directory.mkdir(mode=0o700)
    outcome=supervise([sys.executable,'-u',str(Path(__file__).resolve()),'--worker'],directory,
        Limits(3200,8*2**30,20*2**30,8*2**30,8*2**30,sample_s=.2,
               total_output_bytes=8*2**30),env=dict(os.environ,CUDA_VISIBLE_DEVICES='',
               OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='1'),total_dir=WORK)
    save(OUT/'evaluation_supervisor_receipt.json',dict(
        wall_s=outcome['elapsed_s'],peak_sampled_RSS=outcome['peak_sampled_tree_rss_bytes'],
        cpu_s=outcome['children_cpu_system_s']+outcome['children_cpu_user_s'],
        returncode=outcome['returncode'],qualification=outcome['qualification'],
        cleanup_verified=outcome['cleanup_verified'],stop_reason=outcome['stop_reason']))
    need(outcome['returncode']==0 and outcome['cleanup_verified'],'Evaluation process status')


if __name__=='__main__':
    if sys.argv[1:]==['--worker']:
        main()
    else:
        run_supervised()
