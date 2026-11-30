"""Verify formal fold receipts, fit-domain separation, and OOF-only coefficients."""
import numpy as np

from train_shrinkage_v68 import dataset,TRAIN,OUT,LEADS,moments,CLIP_EPS
from produce_events_v68 import load,sha,require,write_once,read_csv


def main():
    checks=[]
    initials=set()
    for d in ('D4','D5'):
        rows,log,ix=dataset(d)
        planned={r['event_id'] for r in rows}
        successful=load(OUT/f'{d}_fold_training_receipts.json')
        failed=load(OUT/f'{d}_fold_failures.json')
        require(len(successful)+len(failed)==len(planned)+(1 if d=='D5' else 0),'Training arm count')
        actual=[r for r in successful if r['held_event']!='FULL']
        require({r['held_event'] for r in actual}|{r['fold'] for r in failed}==planned,'Fold roles')
        for r in successful:
            held=r['held_event']
            p=TRAIN/f'{d}_{held}'
            need=[i for i,x in enumerate(rows) if x['event_id']!=held]
            no=[i for i,x in enumerate(rows) if x['event_id']==held]
            n=load(p/'normalization.json')
            independent=np.log(np.exp(log[np.unique(ix[need,:3])]))
            require(n['fit_unique_indices']==np.unique(ix[need,:3]).tolist() and
                    not set(n['fit_unique_indices'])&set(ix[no,:3].ravel()) and
                    np.allclose(n['mean'],independent.mean(axis=(0,2,3)),rtol=0,atol=5e-13) and
                    np.allclose(n['std'],independent.std(axis=(0,2,3)),rtol=0,atol=5e-13),'Fold-only moments')
            seq=read_csv(p/'sequence.csv')
            require(r['updates']==200 and r['parameter_count']==1027 and
                    sha(p/'checkpoint.pt')==r['checkpoint_SHA256'] and
                    sha(p/'parameter_packet.bin')==r['packet_SHA256'] and
                    sha(p/'sequence.csv')==r['sequence_SHA256'] and
                    sha(p/'normalization.json')==r['normalization_SHA256'] and
                    len(seq)==200 and all(int(s['window_index']) in need and
                    s['sample_id']==rows[int(s['window_index'])]['sample_id'] for s in seq),'Train sampling contract')
            initials.add(r['initialize_SHA256'])
            if no:
                require(np.array_equal(np.load(p/'held_indices.npy'),no) and
                        sha(p/'correction.npy')==r['correction_SHA256'],'OOF held output')
            checks.append(dict(dataset=d,held_event=held,trained_only_on=r['training_events'],updates=200))
        coef=load(OUT/f'{d}_shrinkage_coefficients.json')
        for h,a in zip(LEADS,coef['lead_coefficients']):
            rr=np.asarray([[n[k] for k in ('Erc','Ec2')] for r in actual for n in r['OOF_means'] if n['lead']==h])
            c,e=rr.mean(axis=0)
            omit=[q[0]/q[1] for q in (np.delete(rr,j,axis=0).mean(axis=0) for j in range(len(rr)))
                  if q[1]>=CLIP_EPS]
            alpha=0 if len(actual)!=len(planned) or e<CLIP_EPS or len(omit)!=len(rr) or min(omit)<=0                      else float(np.clip(c/e,0,1))
            require(np.isclose(alpha,a['alpha'],rtol=0,atol=1e-14),'TRAIN-only alpha derivation')
    require(len(initials)==1 and len(checks)==9,'Nine successful plus one preserved failed launch')
    write_once(OUT/'independent_training_verification.json',dict(successful_arms=9,failed_arms=1,
                  invoked_formal_arms=10,known_completed_optimizer_updates=1800,
                  failed_arm_updates='unknown, no receipt',one_shared_initial_identity=True,
                  held_event_and_normalization_checks=checks,validation_data_used_to_fit=False))
    print('TRAIN_FOLDS_AND_COEFFICIENTS_VERIFIED',flush=True)


if __name__=='__main__':
    main()
