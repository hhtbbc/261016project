"""Isolated V68 forecasts, conditional scoring, and paired shrinkage energy audit."""
import hashlib
import os
import resource
import subprocess
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from evaluate_matched_validation_v67 import (score,self_test,read_target,extract,key,stage,sync,save)
from run_native_density_baselines_v59 import need,read_csv,readonly,seal,table,worker,SHAPE
from produce_events_v68 import OUT,LOCAL,ROOT,EVENTS,H,at,utc,load,sha,require,pinned,write_once
from train_shrinkage_v68 import TRAIN,LEADS

V66=ROOT/'experiments/thermosphere_matched_residual_training_v66'
V67=ROOT/'experiments/thermosphere_matched_validation_v67'
WORK=LOCAL/'isolated_validation'
METHODS=('Persistence','LogLinear','LocalTimePersistence','DailyPersistence','P-CNN','M1','M2','M3','M4')
REGIONS=('global','north_polar','south_polar','low_density','ilev_00','ilev_28')


def eligible_validation():
    failed = OUT/'run_receipts/VAL4_failure.json'
    if not failed.is_file():
        return ('VAL3','VAL4')
    status = load(LOCAL/'val4/status.json')
    need(load(failed)['run_id']==load(OUT/'run_receipts/VAL4_claim.json')['run_id']
         and status['returncode']==14 and status['cleanup_verified']
         and not (OUT/'VAL4_run_receipt.json').exists(),'VAL4 fail-closed scope')
    return ('VAL3',)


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
             r['event_id']==EVENTS[tag][0] and r['independent_science_status']=='MODEL_SELECTION_VALIDATION_FRESH_V68',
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
    need(len(result)==sum({'VAL3':4,'VAL4':2}[tag] for tag in tags) and
         len(targets)==3*len(result) and len(all_rows)==9*len(result),'Validation sample size')
    for kind in ('history','periodic','target'):
        table(OUT/f'validation_{kind}_index.csv',[x for x in all_rows if x['stage']==kind])
    save(OUT/'validation_run_receipts.json',summary)
    return result,targets


def model_packets():
    old=load(pinned(V66/'checkpoint_manifest.json'))
    new=load(OUT/'D5_fold_training_receipts.json')
    full=[r for r in new if r['held_event']=='FULL']
    need(len(full)==1 and len(new)==6 and len(load(OUT/'D4_fold_training_receipts.json'))+
             len(load(OUT/'D4_fold_failures.json'))==4,'Ten-arm evidence')
    folders={'P-CNN':V66/'data_local/P','M1':V66/'data_local/LT','M3':TRAIN/'D5_FULL'}
    expected={'P-CNN':old['P'],'M1':old['LT'],'M3':full[0]}
    packets={}
    for tag,folder in folders.items():
        p=folder/'parameter_packet.bin'
        ck=folder/'checkpoint.pt'
        r=expected[tag]
        need(p.resolve()==p and ck.resolve()==ck and sha(p)==r['packet_SHA256'] and
             sha(ck)==r['checkpoint_SHA256'] and r['updates']==200,'Frozen inference asset')
        packets[tag]=p.read_bytes()
    alpha_records={data:load(OUT/f'{data}_shrinkage_coefficients.json') for data in ('D4','D5')}
    need(alpha_records['D5']['fit_available'] and (alpha_records['D4']['fit_available'] or
         all(x['alpha']==0 and x['fallback']=='incomplete_leave_one_event_estimation_safe_zero'
             for x in alpha_records['D4']['lead_coefficients'])),'Uncertified shrinkage inputs')
    alphas={name:[r['alpha'] for r in alpha_records[name]['lead_coefficients']]
            for name in ('D4','D5')}
    need(all(len(v)==3 and all(0<=x<=1 for x in v) for v in alphas.values()),'Invalid alpha')
    receipts=dict(inputs={k:{n:r[n] for n in ('checkpoint_SHA256','packet_SHA256')} for k,r in expected.items()},
                  alpha=alphas,D4_coefficients_fitted=alpha_records['D4']['fit_available'],D5_added_training_only=True)
    packets.update(M2=packets['M1'],M4=packets['M3'])
    return packets,receipts,alphas


def build(name,source,flags):
    p=WORK/name
    subprocess.run(['/usr/bin/gcc','-static','-O2','-ffp-contract=off','-Wall','-Wextra','-Werror',
                    *flags,str(ROOT/'scripts'/source),'-lm','-o',str(p)],
                   env={'PATH':'/usr/bin:/bin','TMPDIR':str(WORK)},timeout=45,check=True)
    return p


def metrics(target,p,samples,lat,threshold,alphas):
    w=np.cos(np.deg2rad(lat))[None,None,:,None]
    rows=[]
    energy=[]
    max_formula=0.
    for kind in ('event_id','cutoff_UTC'):
        for group in sorted({r[kind] for r in samples}):
            for j,h in enumerate(LEADS):
                idx=[i for i,s in enumerate(samples) if s[kind]==group and int(s['lead_hours'])==h]
                y,x=target[idx],p[:,idx]
                common=np.all(np.isfinite(x)&(x>0),axis=0)
                strata={'global':True,'north_polar':lat[None,None,:,None]>=60,
                        'south_polar':lat[None,None,:,None]<=-60,'low_density':y<=threshold[None,:,None,None]}
                strata.update({f'ilev_{l:02}':np.arange(29)[None,:,None,None]==l for l in range(29)})
                for domain,mask in strata.items():
                    stats={}
                    for k,name in enumerate(METHODS):
                        for pairing,mb in [('own',None),('common',common)]:
                            row=dict(group_key=kind,group=group,lead=h,domain=domain,mask=pairing,
                                     method=name,**score(y,x[k],w,mask,mb))
                            rows.append(row)
                            if pairing=='common':
                                stats[name]=row['log_rmse']
                    common_mask=np.isfinite(y)&(y>0)&common&mask
                    if not common_mask.any():
                        continue
                    weights=np.broadcast_to(w,y.shape)[common_mask]
                    avg=lambda x:float(np.average(x,weights=weights))
                    Y=np.log(y[common_mask])
                    for k,m,b,raw,alpha in [(4,'P-CNN',0,4,1),(5,'M1',2,5,1),(6,'M2',2,5,alphas['D4'][j]),
                                          (7,'M3',2,7,1),(8,'M4',2,7,alphas['D5'][j])]:
                        bg=np.log(x[b][common_mask])
                        r=Y-bg
                        c=np.log(x[k][common_mask])-bg
                        raw_c=np.log(x[raw][common_mask])-bg
                        er,ec,rc=avg(r*r),avg(c*c),avg(r*c)
                        cross_unscaled=avg(r*raw_c)
                        energy_unscaled=avg(raw_c*raw_c)
                        gain=stats[METHODS[b]]**2-stats[m]**2
                        reconstructed=2*rc-ec
                        analytic=2*alpha*cross_unscaled-alpha**2*energy_unscaled
                        err=max(abs(gain-reconstructed),abs(gain-analytic))
                        need(err<2e-15,'Independent shrinkage energy closure')
                        max_formula=max(max_formula,err)
                        mu,nu=avg(r),avg(c)
                        s1,s2=avg((r-mu)**2),avg((c-nu)**2)
                        energy.append(dict(group_key=kind,group=group,lead=h,domain=domain,method=m,alpha=alpha,
                             n=len(r),background_RMS=er**.5,correction_RMS=ec**.5,ratio=(ec/er)**.5 if er else None,
                             correction_mean=nu,residual_mean=mu,log_bias=nu-mu,
                             weighted_corr=avg((r-mu)*(c-nu))/(s1*s2)**.5 if s1 and s2 else None,
                             twice_cross=2*rc,correction_energy=ec,unscaled_Erc=cross_unscaled,
                             unscaled_Ec2=energy_unscaled,actual_gain=gain,analytic_shrunk_gain=analytic))
    keyfields=('group_key','group','lead','domain','mask','method')
    lookup={tuple(r[k] for k in keyfields):r for r in rows}
    for k,r in lookup.items():
        for name,label in [('LocalTimePersistence','LT'),('DailyPersistence','Daily'),('M1','M1'),('M3','M3')]:
            den=lookup[(*k[:-1],name)]['log_rmse']
            r[f'log_RMSE_delta_pct_vs_{label}']=100*(r['log_rmse']/den-1) if den and r['log_rmse'] is not None else None
    gl=[r for r in rows if r['group_key']=='event_id' and r['domain']=='global']
    table(OUT/'global_metrics.csv',gl)
    table(OUT/'cutoff_metrics.csv',[r for r in rows if r['group_key']=='cutoff_UTC'])
    table(OUT/'layer_metrics.csv',[r for r in rows if r['domain'].startswith('ilev_')])
    table(OUT/'regional_metrics.csv',[r for r in rows if r['domain'] in ('north_polar','south_polar','low_density')])
    table(OUT/'residual_energy_decomposition.csv',energy)
    events=sorted({r['event_id'] for r in samples})
    main=[r for r in gl if r['mask']=='common']
    macro=[]
    for h in LEADS:
        for name in METHODS:
            r=[r for r in main if r['lead']==h and r['method']==name]
            need(len(r)==len(events),'Event macro')
            macro.append(dict(lead=h,method=name,event_count=len(events),**{k:float(np.mean([x[k] for x in r]))
                                                 for k in ('log_rmse','rmse','relative_rmse')}))
    if len(events)==2:
        table(OUT/'two_event_macro_metrics.csv',macro)
    champions=[]
    for e in events:
        for h in LEADS:
            v={r['method']:r for r in main if r['group']==e and r['lead']==h}
            i=[j for j,s in enumerate(samples) if s['event_id']==e and int(s['lead_hours'])==h]
            t=target[i]
            use=np.isfinite(t)&(t>0)&np.all(np.isfinite(p[:,i])&(p[:,i]>0),axis=0)
            weight=np.where(use,w,0)
            for name,r in v.items():
                diff=np.where(use,np.log(p[METHODS.index(name),i]/t),0)
                need(use.sum()==r['valid_count'] and np.isclose(np.sqrt(np.sum(weight*diff**2)/weight.sum()),
                     r['log_rmse'],rtol=1e-12,atol=0),'Independent global metric')
            champions.append(dict(event=e,lead=h,best=min(v,key=lambda m:v[m]['log_rmse']),
                             best_core=min(('M1','M2','M3','M4'),key=lambda m:v[m]['log_rmse']),
                             **{m:v[m]['log_rmse'] for m in METHODS}))
    ai=('P-CNN','M1','M2','M3','M4')
    selected=[name for name in ai if all(r[name]<min(r['LocalTimePersistence'],r['DailyPersistence'])
                                        for r in champions)]
    decision = 'INCONCLUSIVE_STRONG_VALIDATION_MISSING_KEEP_PHYSICAL_BASELINES'
    if len(events)==2:
        decision = ('NONE_KEEP_PHYSICAL_BASELINES' if not selected else
                    min(selected,key=lambda m:float(np.mean([r[m] for r in champions]))))
    save(OUT/'matched_model_comparison.json',dict(event_lead=champions,alphas=alphas,
              predeclared_eligible_AI=selected if len(events)==2 else None,AI_selection=decision,
              event_count=len(events)))
    save(OUT/'event_exposure_registry.json',{e:{'role':'MODEL_SELECTION_VALIDATION_EXPOSED','final_test':False}
                                           for e in events})
    return len(energy),max_formula


def main():
    started=time.monotonic()
    os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:4]))
    need(WORK.resolve()==WORK and not WORK.exists(),'One-shot validation attempt')
    self_test()
    need((OUT/'independent_training_verification.json').is_file(),'Training independent receipt')
    tags=eligible_validation()
    save(OUT/'validation_scope_lock.json',dict(approved=tags,
        VAL4='AUTHORIZED' if len(tags)==2 else 'ENGINEERING_FAIL_WITHHELD',
        two_event_model_selection_enabled=len(tags)==2))
    groups,targets=scope(tags)
    packets,identity,alphas=model_packets()
    threshold=np.asarray(load(pinned(V67/'frozen_evaluation_protocol.json'))[
                         'low_density_p5_unique_152_TRAIN_target_fields_kg_m3'])
    save(OUT/'frozen_evaluation_protocol.json',dict(methods=METHODS,alphas=alphas,
                   main='area weighted native-grid log RMSE, per event x lead, no retuning',
                   low_density_P5=threshold.tolist(),reference='V67 TRAIN P5 frozen',
                   kernel_SHA256=sha(ROOT/'scripts/evaluate_locked_events_v64.py'),
                   evaluator_SHA256=sha(Path(__file__)),
                   model_selection='AI eligible only if strictly better than both untrained LT and Daily in all six event-lead cells; choose lowest event-lead mean if multiple, otherwise retain physical baselines.'))
    save(OUT/'checkpoint_manifest.json',identity)
    WORK.mkdir(mode=0o700)
    workers={'base':build('base','baseline_worker_v67.c',())}
    for n in METHODS[4:]:
        options=[] if n=='P-CNN' else ['-DLT_BACKGROUND']
        if n in ('M2','M4'):
            a=alphas['D4' if n=='M2' else 'D5']
            options+=['-DSHRINK_COEFFS={'+','.join(repr(v) for v in a)+'}']
        workers[n]=build(n,'shrinkage_worker_v68.c',options)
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
                q=np.frombuffer(raw,dtype='<f8').reshape(4,3,*SHAPE)[2,i]
                need(np.array_equal(q,np.take(pattern[2],(np.arange(72)+3*(h+1))%72,axis=-1)),
                     'Periodic seam or eastward sign')
        sentinel.write_bytes(b'synthetic future')
        probes[name]=dict(denials=denied,synthetic_poison_invariant=True)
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
        f=np.frombuffer(b''.join(parts),dtype='<f8').reshape(9,3,*SHAPE)
        for j,h in enumerate(LEADS):
            need(np.array_equal(f[0,j],x[2]) and np.array_equal(f[3,j],daily[j]) and
                 np.array_equal(f[2,j],np.take(x[2],(np.arange(72)+3*(h+1))%72,axis=-1)) and
                 np.allclose(f[1,j],np.exp(np.log(x[2])+(h+1)*(np.log(x[2])-np.log(x[1]))),rtol=7e-14,atol=0),
                 'Baseline formula audit')
            for name,raw,short in [('D4',5,6),('D5',7,8)]:
                expected=f[2,j]*np.power(f[raw,j]/f[2,j],alphas[name][j])
                need(np.allclose(f[short,j],expected,rtol=3e-15,atol=0),'Independent shrinkage forecast')
        local_rows=[]
        for j,r in enumerate(group['target']):
            for name,a in zip(METHODS,f[:,j]):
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
    need(len(predictions)==len(targets)*len(METHODS) and len(access)==len(targets)*2 and len(locks)==len(groups),'Staged forecast count')
    save(OUT/'isolation_probe_results.json',probes)
    save(OUT/'temporal_overlap_audit.json',dict(overlaps=overlap,target_reads_before_lock=0))
    save(OUT/'history_extraction_receipts.json',access)
    table(OUT/'prediction_manifest.csv',predictions)
    included=('prediction_manifest.csv','checkpoint_manifest.json','frozen_evaluation_protocol.json',
              'isolation_probe_results.json','temporal_overlap_audit.json','history_extraction_receipts.json',
              'validation_scope_lock.json','validation_target_index.csv')
    lock=save(OUT/'prediction_lock.json',dict(manifest_SHA256={n:sha(OUT/n) for n in included},
             cutoff_locks={p.name:h for p,h in locks.values()},fields=len(predictions)))
    lookup={(r['record_id'],r['method']):r for r in read_csv(OUT/'prediction_manifest.csv')}
    sequence=sorted(targets.values(),key=lambda r:(r['cutoff_UTC'],r['lead_hours']))
    need(set(lookup)=={(t['record_id'],m) for t in sequence for m in METHODS} and
         all(sha(p)==h for p,h in locks.values()) and sha(OUT/'prediction_lock.json')==lock,'Locked scope')
    need(all(sha(OUT/n)==h for n,h in load(OUT/'prediction_lock.json')['manifest_SHA256'].items()),
         'Forecast bundle changed')
    preds=[]
    for name in METHODS:
        values=[]
        for r in sequence:
            f=lookup[r['record_id'],name]
            p=WORK/f['file']
            need(p.resolve()==p and p.stat().st_mode&0o777==0o444 and sha(p)==f['SHA256'] and
                 f['run_id']==r['run_id'] and f['UTC']==r['UTC'] and f['cutoff_UTC']==r['cutoff_UTC'],
                 'Prediction identity before release')
            values.append(np.fromfile(p,dtype='<f8').reshape(SHAPE))
        preds.append(values)
    save(OUT/'evaluation_authorization_receipt.json',dict(conditional=True,lock_SHA256=lock,
                  exact_TARGET_SHA256=sha(OUT/'validation_target_index.csv'),permitted_fields=len(targets),
                  histories=len(access),overlap_histories=len(overlap),future_labels_read_before_lock=0))
    target=[read_target(r,coordinates) for r in sequence]
    table(OUT/'target_extraction_manifest.csv',[r for _,r in target])
    y=np.stack([v for v,_ in target])
    p=np.array(preds)
    readonly(WORK/'targets.bin',y.tobytes())
    readonly(WORK/'forecasts.bin',p.tobytes())
    n,err=metrics(y,p,sequence,coordinates['lat'],threshold,alphas)
    save(OUT/'independent_validation_verification.json',dict(global_recomputed=len(tags)*len(LEADS)*len(METHODS),
         energy_rows=n,max_energy_formula_difference=err,methods=9,prediction_fields=len(predictions),
         prediction_values=int(p.size),comparison_targets=len(targets),overlap_histories=len(overlap),Swarm_reads=0,
         training_during_evaluation=0,frozen_prediction_lock_SHA256=lock,elapsed_s=time.monotonic()-started,
         peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    print('V68_VALIDATION_SCORED',flush=True)


if __name__=='__main__':
    main()
