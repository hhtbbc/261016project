"""D5 paired input-only ablation. No validation data are opened."""
import hashlib
import os
import sys
import time
import numpy as np
import torch

from produce_events_v69 import OUT, LOCAL, ROOT, V68, load, pinned, require, sha, write_once, execution_lock, env
from train_shrinkage_v68 import TinyDirectCNN, vector, cpu, TRAIN as OLD_TRAIN
from runtime.supervisor import Limits, supervise
from run_native_density_baselines_v59 import read_csv, table

WORK=LOCAL/'train'
SEEDS=(42,43,44)
ARMS=('RAW','ALIGNED')
LEADS=(1,3,6)
HASHES={'density_kg_m3.npy':'0c90c51efe73da32d0f3078f0e07a669a581e42810f64cda5139e3d628ac49fc',
        'sample_field_indices.npy':'ba63774874cb3a49b1ccccfac07fbd2a96bda617fde15de37f65458f85b8f489'}


def alignment(z):
    return np.stack([np.take(field,(np.arange(72)+shift)%72,axis=-1)
                     for field,shift in zip(z,(6,3,0))])


def validate_alignment():
    x=np.arange(72)
    phase=lambda offset: np.cos(2*np.pi*(x+offset)/72)
    z=np.stack([phase(-6),phase(-3),phase(0)])
    for test in (z,z.copy(order='F'),z[:,::-1][:,::-1]):
        require(np.allclose(alignment(test),np.broadcast_to(z[-1],z.shape),atol=1e-14),'Eastward sampling')
        require(np.allclose(alignment(test).mean(-1),test.mean(-1),atol=1e-14)
                and np.allclose(alignment(test).std(-1),test.std(-1)),'Normalization invariance')
    ids=np.tile(x,(3,1))
    require(np.array_equal(alignment(ids)[:,70:],[[4,5],[1,2],[70,71]]),'Periodic seam')
    for h in LEADS:
        drift=.2
        recent=phase(0)
        prev=phase(-3)-drift
        d=recent-np.roll(prev,-3)
        beta=-3*np.expm1(-(h+1)/3)
        y=np.roll(recent+beta*d,-3*(h+1))
        require(np.allclose(y,phase(3*(h+1))+beta*drift,atol=1e-14),'Damped LT trend')
    return dict(east_offsets=[6,3,0],seam=True,layouts=True,normalization=True,damped_trend=True)


def arm(kind,seed):
    begin=time.monotonic()
    print('HEARTBEAT: CPU setup, optimizer updates=0',flush=True)
    cpu()
    torch.random.default_generator.manual_seed(seed)
    model=TinyDirectCNN().cpu()
    init=hashlib.sha256(vector(model).tobytes()).hexdigest()
    require(vector(model).size==1027,'Model size')
    norm=load(pinned(V68/'expanded_train_normalization.json'))
    f=OLD_TRAIN/'D5'
    z=np.log(np.load(f/'density_kg_m3.npy').astype('f8'))
    ix=np.load(f/'sample_field_indices.npy')
    require(len(ix)==285,'Frozen window count')
    w=np.cos(np.deg2rad(load(pinned(ROOT/'experiments/thermosphere_multi_event_training_dataset_v65/data_quality_report.json'))['coordinates']['lat']))
    weight=torch.as_tensor(w.astype('f4').reshape(1,1,36,1))
    denom=weight.sum()*29*72*3
    mu,std=(np.asarray(norm[n],dtype='f4').reshape(29,1,1,1) for n in ('mean','std'))
    zero=torch.zeros(29,3,36,72)
    opt=torch.optim.Adam(model.parameters(),lr=.001)
    seq=OUT/f'sampling_seed{seed}.csv'
    losses=[]
    ticks=time.monotonic()
    diagnostic=[]
    diagnostic_wall=0.
    def tensors(j):
        history=z[ix[j,:3]]
        lt=np.stack([np.roll(history[2],-3*(h+1),axis=-1) for h in LEADS])
        data=alignment(history) if kind=='ALIGNED' else history
        return (torch.from_numpy((data.transpose(1,0,2,3).astype('f4')-mu)/std),
                torch.from_numpy((z[ix[j,3:]]-lt).transpose(1,0,2,3).astype('f4')))
    def fixed(step):
        before=time.monotonic()
        with torch.inference_mode():
            x,y=tensors(0)
            d=model(x,zero)-y
            diagnostic.append(dict(step=step,train_window_index=0,
                log_RMSE=float(((weight*d.square()).sum()/denom).sqrt()),
                log_MAE=float((weight*d.abs()).sum()/denom)))
        return time.monotonic()-before
    diagnostic_wall+=fixed(0)
    for r in read_csv(seq):
        j,step=int(r['window_index']),int(r['step'])
        x,y=tensors(j)
        opt.zero_grad(set_to_none=True)
        prediction=model(x,zero)
        if step==1:
            require(torch.count_nonzero(prediction).item()==0,'Initial zero head')
        err=prediction-y
        loss=(weight*err.abs()).sum()/denom
        require(torch.isfinite(loss).item(),'Finite loss')
        loss.backward()
        grad=float(torch.sqrt(sum(p.grad.detach().square().sum() for p in model.parameters())))
        require(np.isfinite(grad),'Finite gradient')
        opt.step()
        losses.append(r|dict(log_MAE=float(loss.detach()),gradient_L2=grad))
        if step%50==0:
            diagnostic_wall+=fixed(step)
        if step==1 or step%20==0:
            print('OPTIMIZER_UPDATES_COMPLETED',step,flush=True)
    require(len(losses)==200 and len(opt.state)==6 and all(int(s['step'])==200 for s in opt.state.values()),'Actual updates')
    duration=time.monotonic()-ticks
    cwd=WORK/f'{kind}_{seed}'
    require(cwd==cwd.resolve()==type(cwd).cwd(),'Arm directory')
    table(cwd/'loss.csv',losses)
    table(cwd/'fixed_training_diagnostic.csv',diagnostic)
    cp=cwd/'checkpoint.pt'
    torch.save(dict(model=model.state_dict(),optimizer=opt.state_dict(),steps=200),cp)
    packet=cwd/'parameter_packet.bin'
    packet.write_bytes(np.r_[vector(model),norm['mean'],norm['std']].astype('<f8').tobytes())
    write_once(cwd/'receipt.json',dict(arm=kind,seed=seed,initial_SHA256=init,updates=200,
        sequence_SHA256=sha(seq),checkpoint_SHA256=sha(cp),packet_SHA256=sha(packet),
        optimization_wall_s=duration-diagnostic_wall,setup_wall_s=ticks-begin,
        diagnostic_wall_s=diagnostic_wall,fixed_diagnostic_SHA256=sha(cwd/'fixed_training_diagnostic.csv')))
    print('TRAIN_COMPLETE',kind,seed,flush=True)


def main():
    if len(sys.argv)==3:
        arm(sys.argv[1],int(sys.argv[2]))
        return
    for name,h in HASHES.items():
        p=OLD_TRAIN/'D5'/name
        require(p.resolve()==p and sha(p)==h,'D5 input identity '+name)
    require(not WORK.exists() and WORK.resolve()==WORK,'One-shot training scope')
    WORK.mkdir(mode=0o700)
    write_once(OUT/'local_time_alignment_tests.json',validate_alignment())
    norm=pinned(V68/'expanded_train_normalization.json')
    require(load(norm)['frames']==295,'Training input normalization')
    write_once(OUT/'training_preregistration.json',dict(seeds=SEEDS,arms=ARMS,updates=200,threads=4,
        parameters=1027,learning_rate=.001,normalization_SHA256=sha(norm),input_data=HASHES,
        optimizer='Adam',sampling='event equal',loss='3-lead area weighted log MAE',
        intentional_difference='Input eastward rotation only; LT background and target coordinates fixed'))
    rows=read_csv(pinned(V68/'expanded_train_sample_manifest.csv'))
    groups={}
    for i,r in enumerate(rows):
        require(r['role']=='TRAIN','Training role')
        groups.setdefault(r['event_id'],[]).append(i)
    require(sorted(map(len,groups.values()))==[6,33,39,54,153],'Five fixed events')
    receipts={}
    for seed in SEEDS:
        rng=np.random.default_rng(seed)
        keys=list(groups)
        sampling=[]
        for s in range(1,201):
            event=keys[rng.integers(len(keys))]
            i=int(rng.choice(groups[event]))
            sampling.append(dict(step=s,event=event,window_index=i,sample_id=rows[i]['sample_id']))
        table(OUT/f'sampling_seed{seed}.csv',sampling)
        for kind in ARMS:
            tag=f'{kind}_{seed}'
            d=WORK/tag
            d.mkdir(mode=0o700)
            write_once(WORK/f'{tag}_claim.json',dict(authorized_processes=1,automatic_retry=False))
            st=supervise([sys.executable,'-u',__file__,kind,str(seed)],d,
                Limits(595,2**32,20*2**30,2**30,2**29,sample_s=.2,term_grace_s=1),
                env=dict(os.environ,OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',OPENBLAS_NUM_THREADS='1'))
            require(st['cleanup_verified'],'Clean process boundary')
            r=dict(wall_s=st['elapsed_s'],cpu_s=st['children_cpu_system_s']+st['children_cpu_user_s'],
                peak_RSS=st['peak_sampled_tree_rss_bytes'],returncode=st['returncode'],stop_reason=st['stop_reason'])
            if st['qualification']=='PASS' and st['returncode']==0:
                r.update(load(d/'receipt.json'))
                require(r['checkpoint_SHA256']==sha(d/'checkpoint.pt') and r['packet_SHA256']==sha(d/'parameter_packet.bin'),
                        'Checkpoint and packet identity')
                table(OUT/f'loss_{tag}.csv',read_csv(d/'loss.csv'))
                table(OUT/f'fixed_training_diagnostic_{tag}.csv',read_csv(d/'fixed_training_diagnostic.csv'))
            receipts[tag]=r
        p,q=(receipts[f'{k}_{seed}'] for k in ARMS)
        if 'updates' in p and 'updates' in q:
            require(p['initial_SHA256']==q['initial_SHA256'] and p['sequence_SHA256']==q['sequence_SHA256'],
                    'Paired seed identity')
    write_once(OUT/'training_receipts.json',receipts)
    write_once(OUT/'paired_seed_sampling_manifest.json',{str(s):sha(OUT/f'sampling_seed{s}.csv') for s in SEEDS})


if __name__=='__main__':
    if len(sys.argv)==3:
        main()
    else:
        with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
            main()
