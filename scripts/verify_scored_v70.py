"""Recompute V70 scores from sealed evaluation caches without reopening DEN."""
import math

import numpy as np

from evaluate_trend_v70 import OUT,WORK,LEADS,SHAPE,sha,load,read_csv,need,save,ROOT


def main():
    lock=load(OUT/'prediction_lock.json')
    protocol=load(OUT/'frozen_evaluation_protocol.json')
    scoped=load(OUT/'evaluation_authorization_receipt.json')
    methods=protocol['methods']
    samples=sorted(read_csv(OUT/'validation_target_index.csv'),
                   key=lambda r:(r['cutoff_UTC'],int(r['lead_hours'])))
    predictions={(r['record_id'],r['method']):r for r in read_csv(OUT/'prediction_manifest.csv')}
    need(len(samples)==45 and len(methods)==11 and len(predictions)==495 and
         lock['fields']==495 and scoped['overlap_histories']==33,'Frozen validation shape')
    need(sha(OUT/'prediction_lock.json')==scoped['lock_SHA256'] and
         sha(OUT/'validation_target_index.csv')==scoped['exact_TARGET_SHA256'],'Release receipts')
    for rel,digest in lock['manifest_SHA256'].items():
        need(sha(OUT/rel)==digest,'Frozen evidence')
    for rel,digest in lock['cutoff_locks'].items():
        need(sha(WORK/rel)==digest,'Frozen cutoff')
    shape=(len(samples),*SHAPE)
    y=np.memmap(WORK/'targets.bin',dtype='<f8',mode='r',shape=shape)
    p=np.memmap(WORK/'forecasts.bin',dtype='<f8',mode='r',shape=(len(methods),*shape))
    for i,method in enumerate(methods):
        for j,r in enumerate(samples):
            row=predictions[r['record_id'],method]
            path=WORK/row['file']
            need(sha(path)==row['SHA256'] and np.array_equal(p[i,j],np.fromfile(path,dtype='<f8').reshape(SHAPE)),
                 'Cache agrees with isolated forecast')
    mask=np.isfinite(y)&(y>0)
    need(np.all(np.isfinite(p)&(p>0)),'Predicted validity')
    equations=('log_rmse','rmse','relative_rmse','mae','bias','log_bias')
    lat=np.arange(-87.5,90,5)
    w=np.cos(np.pi*lat/180)[None,None,:,None]
    thresholds=np.asarray(protocol['low_density_P5'])[None,:,None,None]
    done=0
    max_abs={key:0. for key in equations}

    def weighted(error,good):
        weights=np.broadcast_to(w,good.shape)[good]
        l1,l2,lb=0.,0.,0.
        a2,arel,ab=0.,0.,0.
        target=error[0][good]
        pred=error[1][good]
        d=pred-target
        logd=np.log(pred/target)
        denominator=math.fsum(weights)
        l1=math.fsum(weights*np.abs(d))/denominator
        l2=math.fsum(weights*d*d)/denominator
        lb=math.fsum(weights*logd)/denominator
        a2=math.fsum(weights*logd*logd)/denominator
        arel=math.fsum(weights*(d/target)**2)/denominator
        ab=math.fsum(weights*d)/denominator
        return dict(log_rmse=math.sqrt(a2),rmse=math.sqrt(l2),relative_rmse=math.sqrt(arel),mae=l1,bias=ab,log_bias=lb)

    rows=read_csv(OUT/'global_metrics.csv')+[r for r in read_csv(OUT/'regional_metrics.csv')
        if r['group_key']=='event_id']
    rows.extend(r for r in read_csv(OUT/'layer_metrics.csv') if r['group_key']=='event_id'
                and r['domain'] in ('ilev_00','ilev_28'))
    for row in rows:
        if row['mask']!='common':
            continue
        select=[i for i,r in enumerate(samples) if r['event_id']==row['group'] and r['lead_hours']==row['lead']]
        m=methods.index(row['method'])
        a,b=y[select],p[m,select]
        valid=mask[select].copy()
        domain=row['domain']
        if domain=='north_polar':
            valid &= lat[None,None,:,None]>=60
        elif domain=='south_polar':
            valid &= lat[None,None,:,None]<=-60
        elif domain=='low_density':
            valid &= a<=thresholds
        elif domain.startswith('ilev_'):
            valid &= np.arange(len(thresholds[0]))[None,:,None,None]==int(domain[-2:])
        need(int(valid.sum())==int(row['valid_count']),'Independent mask count')
        if not valid.any():
            need(all(not row[key] for key in equations),'Empty region accounting')
            continue
        result=weighted((a,b),valid)
        for key in equations:
            delta=abs(result[key]-float(row[key]))
            need(delta<=max(3e-15,abs(result[key])*5e-12),f'Independent metric difference {key}')
            max_abs[key]=max(max_abs[key],delta)
        done+=1
    save(OUT/'sealed_cache_independent_verification.json',dict(
        checked_metrics=done*len(equations),max_abs=max_abs,fields=len(predictions),labels=len(samples),
        extra_native_DEN_decodes=0,lock_SHA256=scoped['lock_SHA256'],finite_positive_forecasts=int(p.size)))


if __name__=='__main__':
    main()
