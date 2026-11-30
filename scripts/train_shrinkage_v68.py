"""TRAIN-only D4/D5 expansion, deterministic leave-one-event training, and shrinkage."""
import hashlib
import os
import resource
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch

from produce_events_v68 import OUT,LOCAL,ROOT,EVENTS,pinned,load,sha,write_once,require,V62,H,utc,at
from run_native_density_baselines_v59 import table,read_csv,SHAPE
from run_independent_predictions_v64 import extract
from train_tiny_direct_v60 import TinyDirectCNN,vector
from runtime.supervisor import Limits,supervise

V65=ROOT/'experiments/thermosphere_multi_event_training_dataset_v65'
OLD=V65/'data_local/training_arrays'
TRAIN=LOCAL/'training'
LEADS=(1,3,6)
NAMES=('x_m3','x_m2','x_m1','y_p1','y_p3','y_p6')
LIMIT=2**32
CLIP_EPS=1e-12


def cpu():
    # Use a separate CPU set from MPI's first-slot CPUs during S1 production.
    os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[-4:]))
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    require(os.environ.get('CUDA_VISIBLE_DEVICES')=='','Explicit CPU environment')
    torch.random.default_generator.manual_seed(42)


def original():
    pins=load(pinned(V65/'training_arrays_SHA256.json'))
    for n,v in pins.items():
        p=OLD/n
        require(p.resolve()==p and sha(p)==v['SHA256'] and p.stat().st_size==v['bytes'],'D4 array '+n)
    r=read_csv(pinned(V65/'hourly_training_sample_manifest.csv'))
    require(len(r)==132 and {a['role'] for a in r}=={'TRAIN'} and len({a['event_id'] for a in r})==4,'D4 manifest')
    return r


def expand():
    start=time.monotonic()
    tag='S1'
    receipt_path=OUT/'run_receipts'/f'{tag}_full.json'
    r=load(receipt_path)
    q=load(OUT/f'{tag}_run_receipt.json')
    require(sha(receipt_path)==q['full_receipt_SHA256'] and r['engineering']=='PASS' and
            r['independent_science_status']=='TRAIN' and r['event_id']==EVENTS[tag][0],'New TRAIN identity')
    plan=load(OUT/'prepared_configs'/tag/'preflight.json')['plan']
    run=ROOT/r['directory']
    require(run.resolve()==run and run.stat().st_mode&0o777==0o500,'Raw custody')
    volume={v['file']:v for v in r['files']}
    raw={at(t['UTC']):t for t in r['time_index']}
    lo,hi=at(plan['core_start']),at(plan['core_end_exclusive'])
    floor=max(lo,at(plan['start'])+14*24*H)
    rows=[]
    old=original()
    used=set()
    for t in sorted(raw):
        reach=[t+k*H for k in (-3,-2,-1,1,3,6)]
        if reach[0]<floor or reach[-1]>=hi:
            continue
        require(all(u in raw for u in reach),'Missing eligible record')
        rows.append(dict(event_id=r['event_id'],run_id=r['run_id'],cutoff_UTC=utc(t),role='TRAIN',
                    fixed_06Z_18Z=utc(t) in plan['cutoffs'],**dict(zip(NAMES,map(utc,reach))),
                    sample_id=hashlib.sha256(f"{r['run_id']}|{utc(t)}|V68".encode()).hexdigest()))
        used.update(reach)
    require(sum(row['fixed_06Z_18Z'] for row in rows)==13,'Fixed dates')
    table(OUT/'expanded_train_sample_manifest.csv',old+rows)
    fields=[raw[t] | {'field_index':168+i,'volume_SHA256':volume[raw[t]['file']]['sha256']}
            for i,t in enumerate(sorted(used))]
    table(OUT/'strong_train_field_manifest.csv',fields)
    write_once(OUT/'expanded_train_scope_lock.json',{n:sha(OUT/n) for n in
               ('expanded_train_sample_manifest.csv','strong_train_field_manifest.csv')})
    d=[]
    coords={}
    receipts=[]
    checked={}
    max_error=0.
    for row in fields:
        path=run/row['file']
        require(path.resolve()==path and path.stat().st_mode&0o777==0o400,'DEN custody')
        if path not in checked:
            checked[path]=sha(path)
        require(checked[path]==row['volume_SHA256'],'Locked source volume')
        arr,rec=extract(row,path,coords)
        cast=arr.astype('<f4')
        max_error=max(max_error,float(np.max(abs(cast/arr-1))))
        require(np.all(np.isfinite(cast)&(cast>0)),'Unsafe cast')
        d.append(cast)
        receipts.append(row | rec)
    table(OUT/'strong_train_field_receipt.csv',receipts)
    for k,v in load(pinned(V65/'data_quality_report.json'))['coordinates'].items():
        require(np.array_equal(v,coords[k]),'D5 grid')
    d5=TRAIN/'D5'
    d5.mkdir()
    den=np.concatenate([np.load(OLD/'density_kg_m3.npy',mmap_mode='r'),np.stack(d)])
    np.save(d5/'density_kg_m3.npy',den,allow_pickle=False)
    log=np.log(den.astype(float))
    lookup={r['UTC']:r['field_index'] for r in fields}
    index_new=np.asarray([[lookup[r[k]] for k in NAMES] for r in rows],dtype=np.int64)
    old_i=np.load(OLD/'sample_field_indices.npy',mmap_mode='r')
    ix=np.concatenate([old_i,index_new])
    np.save(d5/'sample_field_indices.npy',ix,allow_pickle=False)
    norm=moments(log,ix,np.arange(len(ix)))
    write_once(OUT/'expanded_train_normalization.json',norm)
    write_once(OUT/'expanded_train_data_receipt.json',dict(events=5,old_windows=132,
             new_windows=len(rows),windows=len(ix),new_fixed=13,new_unique_fields=len(fields),
             unique_fields=len(den),unique_history=len(np.unique(ix[:,:3])),targets=ix[:,3:].size,
             working_seconds=time.monotonic()-start,max_cast_relative_error=max_error,
             density_invalid=0,local_array_SHA256={p.name:sha(p) for p in d5.glob('*.npy')}))


def moments(log,idx,train):
    unique=np.unique(idx[train,:3])
    z=log[unique]
    mu=z.mean(axis=(0,2,3))
    std=z.std(axis=(0,2,3))
    require(np.isfinite(mu).all() and np.isfinite(std).all() and min(std)>0,'Fold scale')
    return dict(fit_unique_indices=unique.tolist(),frames=len(unique),mean=mu.tolist(),std=std.tolist(),
                fit_roles=['TRAIN'],method='Population moments, unique input time fields only')


def dataset(data):
    if data=='D4':
        rows=read_csv(V65/'hourly_training_sample_manifest.csv')
        path=OLD
    else:
        lock=load(OUT/'expanded_train_scope_lock.json')
        require(sha(OUT/'expanded_train_sample_manifest.csv')==lock['expanded_train_sample_manifest.csv'],'D5 scope')
        rows=read_csv(OUT/'expanded_train_sample_manifest.csv')
        path=TRAIN/'D5'
    x=np.load(path/'density_kg_m3.npy',mmap_mode='r')
    ix=np.load(path/'sample_field_indices.npy',mmap_mode='r')
    require(len(ix)==len(rows) and x.shape[1:]==SHAPE and all(r['role']=='TRAIN' for r in rows),'Dataset dimensions')
    return rows,np.log(x.astype(float)),ix


def train_arm(data,held):
    cpu()
    home=Path.cwd()
    require(home.resolve()==home and home==TRAIN/f'{data}_{held}','Arm isolation directory')
    rows,log,ix=dataset(data)
    groups={e:np.asarray([i for i,r in enumerate(rows) if r['event_id']==e])
            for e in dict.fromkeys(r['event_id'] for r in rows)}
    drop=[] if held=='FULL' else groups[held]
    pool={e:i for e,i in groups.items() if e!=held}
    tr=np.concatenate(list(pool.values()))
    norm=moments(log,ix,tr)
    require(not set(norm['fit_unique_indices'])&set(ix[drop,:3].ravel()),'Held event normalization leakage')
    write_once(home/'normalization.json',norm)
    rng=np.random.default_rng(42)
    keys=list(pool)
    samples=[]
    for s in range(1,201):
        event=keys[int(rng.integers(len(keys)))]
        i=int(rng.choice(pool[event]))
        samples.append(dict(step=s,window_index=i,event=event,sample_id=rows[i]['sample_id']))
    table(home/'sequence.csv',samples)
    model=TinyDirectCNN().cpu()
    initial=hashlib.sha256(vector(model).tobytes()).hexdigest()
    opt=torch.optim.Adam(model.parameters(),lr=.001)
    w=np.cos(np.deg2rad(load(V65/'data_quality_report.json')['coordinates']['lat']))
    weight=torch.from_numpy(w.astype('f4').reshape(1,1,36,1))
    denom=weight.sum()*29*72*3
    mu,std=(np.asarray(norm[n],dtype='f4').reshape(29,1,1,1) for n in ('mean','std'))
    zero=torch.zeros((29,3,36,72),dtype=torch.float32,device='cpu')

    def tensors(i):
        z=log[ix[i,:3]]
        base=np.stack([np.take(z[2],(np.arange(72)+3*(h+1))%72,axis=-1) for h in LEADS])
        label=log[ix[i,3:]]-base
        xx=(z.transpose(1,0,2,3).astype('f4')-mu)/std
        return torch.from_numpy(xx),torch.from_numpy(label.transpose(1,0,2,3).astype('f4')),label

    tick=time.monotonic()
    losses=[]
    with torch.inference_mode():
        require(torch.count_nonzero(model(tensors(int(tr[0]))[0],zero)).item()==0,'Zero head contract')
    for a in samples:
        if a['step']==1 or a['step']%20==0:
            print('OPTIMIZER_UPDATES_COMPLETED',a['step']-1,flush=True)
        x,y,_=tensors(a['window_index'])
        opt.zero_grad(set_to_none=True)
        loss=torch.sum(weight*(model(x,zero)-y).abs())/denom
        require(torch.isfinite(loss).item(),'Divergent training')
        loss.backward()
        gradient=float(torch.sqrt(sum((p.grad.detach()**2).sum() for p in model.parameters())))
        require(np.isfinite(gradient),'Divergent gradient')
        opt.step()
        losses.append(a | dict(loss=float(loss.detach()),gradient_L2=gradient))
    table(home/'training.csv',losses)
    record={'parameter_count':1027,'updates':200,'data':data,'held_event':held,
            'training_events':list(pool),'train_windows':len(tr),'held_windows':len(drop),
            'normalization_SHA256':sha(home/'normalization.json'),'sequence_SHA256':sha(home/'sequence.csv'),
            'initialize_SHA256':initial,'final_vector_SHA256':hashlib.sha256(vector(model).tobytes()).hexdigest(),
            'exposure':dict(Counter(a['event'] for a in samples))}
    require(all(int(p['step'])==200 for p in opt.state.values()) and len(opt.state)==6,'Optimizer update count')
    ck=home/'checkpoint.pt'
    torch.save(dict(state_dict=model.state_dict(),optimizer=opt.state_dict(),
                    torch_rng=torch.get_rng_state(),steps=200),ck)
    packet=home/'parameter_packet.bin'
    packet.write_bytes(np.r_[vector(model),norm['mean'],norm['std']].astype('<f8').tobytes())
    record.update(checkpoint_SHA256=sha(ck),packet_SHA256=sha(packet))
    if len(drop):
        correction=np.lib.format.open_memmap(home/'correction.npy',mode='w+',dtype='<f4',
                                              shape=(len(drop),3,*SHAPE))
        rr=np.zeros((3,4))
        with torch.inference_mode():
            for j,i in enumerate(drop):
                x,_,r=tensors(i)
                c=model(x,zero).numpy().transpose(1,0,2,3).astype(float)
                correction[j]=c
                area=w[None,None,:,None]
                for v,x in enumerate((r*r,c*c,r*c,(r-c)**2)):
                    rr[:,v]+=(x*area).sum(axis=(1,2,3))/(29*72*w.sum())
        correction.flush()
        np.save(home/'held_indices.npy',drop,allow_pickle=False)
        record['OOF_means']=[dict(lead=h,Er2=a,Ec2=b,Erc=c,remaining_MSE=d)
                             for h,(a,b,c,d) in zip(LEADS,rr/len(drop))]
        record['correction_SHA256']=sha(home/'correction.npy')
    record.update(working_s=time.monotonic()-tick,peak_self_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    write_once(home/'receipt.json',record)
    print('TRAIN_ARM_COMPLETE',data,held,flush=True)


def train_group(data):
    rows,_,_=dataset(data)
    events=list(dict.fromkeys(r['event_id'] for r in rows))
    folds=events+(['FULL'] if data=='D5' else [])
    receipts=[]
    failed=[]
    for fold in folds:
        directory=TRAIN/f'{data}_{fold}'
        require(directory.resolve()==directory,'Unsafe fold directory')
        if directory.exists():
            status=load(directory/'status.json')
            require(status['qualification']=='FAIL' and status['cleanup_verified'] and
                    not (directory/'receipt.json').exists(),'Prior claim must be preserved')
            failed.append(dict(fold=fold,supervised_wall_s=status['elapsed_s'],
                               sampled_RSS_bytes=status['peak_sampled_tree_rss_bytes'],
                               stop_reason=status['stop_reason'],updates='UNKNOWN_NO_RECEIPT'))
            continue
        directory.mkdir(mode=0o700)
        write_once(TRAIN/f'{data}_{fold}_claim.json',dict(attempts=1,updates=200,retry=False))
        s=supervise([sys.executable,'-B',str(Path(__file__).resolve()),'arm',data,fold],
                    directory,Limits(595,LIMIT,20*2**30,2**30,2**29,sample_s=.2,term_grace_s=1),
                    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',
                             OPENBLAS_NUM_THREADS='1'))
        require(s['cleanup_verified'],'Training process cleanup')
        if s['qualification']!='PASS' or s['returncode']!=0:
            failed.append(dict(fold=fold,supervised_wall_s=s['elapsed_s'],
                               sampled_RSS_bytes=s['peak_sampled_tree_rss_bytes'],
                               stop_reason=s['stop_reason'],updates='UNKNOWN_NO_RECEIPT'))
            continue
        r=load(directory/'receipt.json')
        r.update(supervised_wall_s=s['elapsed_s'],sampled_RSS_bytes=s['peak_sampled_tree_rss_bytes'])
        receipts.append(r)
    write_once(OUT/f'{data}_fold_failures.json',failed)
    write_once(OUT/f'{data}_fold_training_receipts.json',receipts)


def estimate(data):
    receipts=[r for r in load(OUT/f'{data}_fold_training_receipts.json') if r['held_event']!='FULL']
    complete=len(receipts)==int(data[-1])
    require(len(receipts)>=2,'Not enough valid OOF folds for descriptive statistics')
    rows=[]
    values=[]
    for h in LEADS:
        source=[next(x for x in r['OOF_means'] if x['lead']==h) for r in receipts]
        e=np.array([[r[k] for k in ('Er2','Ec2','Erc')] for r in source])
        a,b,c=e.mean(axis=0)
        raw=c/b if b>=CLIP_EPS else None
        omitted=[np.delete(e,j,axis=0).mean(axis=0) for j in range(len(e))]
        diagnostic=[float(y[2]/y[1]) if y[1]>=CLIP_EPS else None for y in omitted]
        unstable=raw is not None and raw>0 and any(x is None or x<=0 for x in diagnostic)
        alpha=float(np.clip(raw,0,1)) if raw is not None and not unstable and complete else 0.
        values.append(dict(lead=h,alpha=alpha,alpha_raw=raw,event_equal_Erc=float(c),event_equal_Ec2=float(b),
                           omit_event_raw=diagnostic,fallback='incomplete_leave_one_event_estimation_safe_zero' if not complete else 'near_zero_denominator' if raw is None else
                           'positive_sign_not_stable_to_omitting_one_event' if unstable else None,
                           event_equal_baseline_RMS=float(np.sqrt(a)),
                           event_equal_unshrunk_RMS=float(np.sqrt(np.mean(e[:,0]-2*e[:,2]+e[:,1]))),
                           same_OOF_shrunk_RMS=float(np.sqrt(a-2*alpha*c+alpha*alpha*b))))
        for j,(r,(r2,c2,rc)) in enumerate(zip(receipts,e)):
            rows.append(dict(dataset=data,event=r['held_event'],lead=h,baseline_RMS=r2**.5,
                             unshrunk_RMS=np.sqrt(r2-2*rc+c2),shrunk_same_OOF_RMS=np.sqrt(r2-2*alpha*rc+alpha*alpha*c2),
                             Erc=rc,Ec2=c2,event_raw_alpha=rc/c2 if c2>=CLIP_EPS else None,
                             trained_without=r['held_event']))
    table(OUT/f'{data}_oof_residual_metrics.csv',rows)
    cross=np.mean([r['event_equal_Erc'] for r in values])
    energy=np.mean([r['event_equal_Ec2'] for r in values])
    write_once(OUT/f'{data}_shrinkage_coefficients.json',dict(lead_coefficients=values,
               global_single_alpha_diagnostic=float(np.clip(cross/energy,0,1)) if energy>=CLIP_EPS else 0.,
               successful_folds=len(receipts),planned_folds=int(data[-1]),fit_available=complete,
               quality='TRAIN OOF fit, same OOF shrunk values are descriptive only' if complete else
                       'INCOMPLETE_OOF; all coefficients are zero safety fallback. Partial event diagnostics only.'))


def main():
    if len(sys.argv)==4 and sys.argv[1]=='arm':
        train_arm(*sys.argv[2:])
        return
    stage=sys.argv[1]
    require(stage in ('D4','D4-remaining','D5'),'Requested authorized training stage')
    cpu()
    require(OUT.resolve()==OUT and LOCAL.resolve()==LOCAL,'Training root')
    if stage=='D4':
        original()
        TRAIN.mkdir(mode=0o700)
        write_once(OUT/'preregistered_experiment_design.json',dict(cnn=1027,seed=42,optimizer='Adam .001',
                    updates=200,device='CPU',D4_LOEO=4,D5_LOEO=5,D5_full=1,
                    event_equal=True,loss='cos(latitude) weighted three-lead log residual MAE',
                    main_comparison='D4/D5 x unshrunk/frozen TRAIN-only shrinkage; validation never fits'))
        write_once(OUT/'alpha_estimation_protocol.json',dict(means='area-weight each event first then mean events equally',
                    per_lead=True,clip=[0,1],denominator_epsilon=CLIP_EPS,
                    unstable='If pooled alpha_raw positive but a one-event-omitted aggregate raw alpha is nonpositive or undefined, use zero.',
                    global_alpha='supplementary equal-lead diagnostic',uses=['V65 TRAIN','S1 TRAIN'],validation_used=False))
    elif stage=='D5':
        require((OUT/'D4_shrinkage_coefficients.json').is_file(),'D4 should already be complete')
        expand()
    data=stage.split('-')[0]
    train_group(data)
    estimate(data)
    print('SHRINKAGE_COMPLETE',stage,flush=True)


if __name__=='__main__':
    main()
