"""Four-arm V51-authorized internal field comparison with field-level interaction."""
import math
import os
from collections import Counter, defaultdict
import numpy as np

from produce_events_v69 import ROOT, SUMMER as OUT, A67, B_SHA, pinned, load, sha, require, write_once
from produce_events_v68 import SUMMER as V68_SUMMER, at
from analyze_driver_sensitivity_v68 import read_frame
from analyze_summer_2021_v67 import S, FIELDS, LATE, T0, RULES, RULE_SHA, independent_gate
from verify_summer_seed_sensitivity_v46 import interpolate_columns
from run_native_density_baselines_v59 import table, read_csv

ARMS=('A1','A2','B1','B2')
CONTRASTS=('seed_A','seed_B','driver_mareqx','driver_junsol','interaction')
EXPECTED_IDS=('a938ae2659a24065b13193052db40199','a98db603cad34ecfb123611b10f29b6c',
              None,'1cd7109ca3ae44598d4f4e89748946a0')


def differences(a,b,c,d):
    first,second,third,fourth=a-b,c-d,c-a,d-b
    v=third-fourth
    finite=np.isfinite(v)
    close=np.max(abs(v[finite]-(second-first)[finite]),initial=0)
    scale=np.max(np.abs((first,second,third,fourth)),initial=0,where=np.isfinite((first,second,third,fourth)))
    require(close<=1e-12*max(scale,1e-30),'Factorial reconstruction')
    return (first,second,third,fourth,v),float(close)


def scope():
    base=load(pinned(A67/'summer_run_receipts.json'))
    b1=load(OUT/'B1_run_receipt.json')
    b2=load(pinned(V68_SUMMER/'B2_run_receipt.json'))
    runs=base|{'B1':b1,'B2':b2}
    for k,id_ in zip(ARMS,EXPECTED_IDS):
        r=runs[k]
        require((id_ is None or r['run_id']==id_) and r['engineering']=='PASS' and
                r['final_step']==33120 and r['model_SHA256']==b1['model_SHA256'] and
               all(r[x]==b1[x] for x in ('datetime_start','datetime_end')),'Four accepted runs')
    for i in ('1','2'):
        aa,bb=(runs[x+i]['input_SHA256'] for x in ('A','B'))
        require(all(aa[n]==bb[n] for n in ('input.inp','seed.nc')) and
                bb['gpi.nc']==B_SHA!=aa['gpi.nc'],'Same seed and deck, only B GPI changes')
    require(runs['A1']['input_SHA256']['gpi.nc']==runs['A2']['input_SHA256']['gpi.nc'] and
            runs['A1']['input_SHA256']['seed.nc']!=runs['A2']['input_SHA256']['seed.nc'],'Controlled factorial')
    ar=pinned(A67/'initial_condition_allowed_record_manifest.csv')
    require(sha(ar)==load(pinned(A67/'initial_condition_read_authorization.json'))['exact_rows_SHA256'],'V67 scope')
    rows=read_csv(ar)
    times=sorted({r['UTC'] for r in rows})
    require(len(rows)==158 and len(times)==79,'Frozen time count')
    b1full=OUT/'run_receipts/B1_full.json'
    require(sha(b1full)==b1['full_receipt_SHA256'],'B1 output inventory')
    b1r=load(b1full)
    b1vol={r['file']:r['sha256'] for r in b1r['files']}
    b2index={r['UTC']:r for r in read_csv(pinned(V68_SUMMER/'B2_native_time_index.csv'))}
    b1index={r['UTC']:r|{'volume_SHA256':b1vol[r['file']]} for r in b1r['time_index']}
    for k,ix in [('B1',b1index),('B2',b2index)]:
        rows.extend(ix[t]|dict(arm=k,directory=runs[k]['directory'],fields=';'.join(FIELDS),
            role='SAME_YEAR_INTERNAL_PHYSICS_ONLY') for t in times)
    by_time=defaultdict(dict)
    digests={}
    manifest=[]
    for row in rows:
        p=ROOT/row['directory']/row['file']
        require(p.resolve()==p and p.stat().st_mode&0o777==0o400 and
                row['run_id']==runs[row['arm']]['run_id'] and row['fields']==';'.join(FIELDS),'Record scope')
        if p not in digests:
            digests[p]=sha(p)
        require(digests[p]==row['volume_SHA256'],'Original volume digest')
        require(row['arm'] not in by_time[row['UTC']],'Unique arm and UTC')
        by_time[row['UTC']][row['arm']]=row
        manifest.append({k:row[k] for k in ('arm','UTC','file','record','volume_SHA256','run_id','directory','fields','role')})
    table(OUT/'allowed_record_manifest.csv',manifest)
    write_once(OUT/'internal_read_authorization.json',dict(
        eligible_fields=FIELDS,UTC_count=len(times),records=len(rows),Swarm=False,
        SHA256=sha(OUT/'allowed_record_manifest.csv')))
    return by_time,runs


def main():
    os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:4]))
    require(sha(RULES)==RULE_SHA,'V51 scientific gates unchanged')
    rules=load(RULES)
    ref,runs=scope()
    global_rows=[]
    detail=[]
    gates=[]
    height_gates=[]
    fails=Counter()
    failures_by_region=Counter()
    slopes=defaultdict(list)
    es=0.
    for t,rs in sorted(ref.items()):
        u=at(t)
        age=int((u-T0).total_seconds()/3600)
        frames=[read_frame(rs[a],u) for a in ARMS]
        grid=frames[0][1]
        require(all(np.array_equal(x,y) for _,g in frames for x,y in zip(grid,g)),'Identical native grid')
        lat=grid[0]
        w=np.cos(np.deg2rad(lat))
        fields=[f for f,_ in frames]
        hfields={}
        for h in rules['common_native_ZG_heights_km']:
            x=[S.interpolation(h,p['ZG'],p['DEN']) for p in fields]
            require(all(np.allclose(a,interpolate_columns(q,h),rtol=2e-12,atol=1e-30,equal_nan=True)
                        for a,q in zip(x,fields)),'Independent native ZG interpolation')
            hfields[h]=x
        for zone,(lo,hi) in rules['latitude_regions'].items():
            use=(lat>=lo)&(lat<=hi)
            for domain,shape in [('native',None),*(('height',h) for h in hfields)]:
                for k in (*FIELDS,'WIND_VECTOR') if shape is None else ('DEN',):
                    if k=='WIND_VECTOR':
                        x=[p['UN'][:,use] for p in fields]
                        y=[p['VN'][:,use] for p in fields]
                        common=np.logical_and.reduce([np.isfinite(a) for a in x+y])
                        du,err=differences(*[np.where(common,a,np.nan) for a in x])
                        dv,err2=differences(*[np.where(common,a,np.nan) for a in y])
                        es=max(es,err,err2)
                        diffs=[np.hypot(a,b) for a,b in zip(du,dv)]
                        wgt=w[None,use,None]
                        denom=np.ones_like(diffs[0])
                        logs=None
                    else:
                        x=([p[k][:,use] for p in fields] if shape is None else [q[use] for q in hfields[shape]])
                        wgt=w[None,use,None] if shape is None else w[use,None]
                        common=np.logical_and.reduce([np.isfinite(a) for a in x])
                        diffs,err=differences(*[np.where(common,a,np.nan) for a in x])
                        es=max(es,err)
                        denom=x[1]
                        logs=None
                        if k=='DEN' or k in S.COMPOSITION:
                            with np.errstate(invalid='ignore',divide='ignore'):
                                lx=[np.log(np.where(common&(a>0),a,np.nan)) for a in x]
                            logs,err=differences(*lx)
                            es=max(es,err)
                    label=dict(UTC=t,hour=age,region=zone,variable=k,domain=domain,height_km=shape)
                    wt=np.broadcast_to(wgt,diffs[0].shape)
                    for j,(n,d) in enumerate(zip(CONTRASTS,diffs)):
                        valid=np.isfinite(d)
                        wt0=wt[valid]
                        z=d[valid]
                        rms=float(np.average(z*z,weights=wt0)**.5) if len(z) else None
                        lr=None
                        if logs is not None:
                            m=np.isfinite(logs[j])
                            if m.any():
                                lr=float(np.average(logs[j][m]**2,weights=wt[m])**.5)
                        floor=1e-8 if k in S.COMPOSITION else 0
                        rel=np.isfinite(denom)&(abs(denom)>floor)&valid
                        rp=None
                        # V51's weighted order-statistic quantile uses the exact same common points.
                        if (k=='DEN' or k in S.COMPOSITION) and rel.any():
                            rp=S.percentile(np.abs(d[rel]/denom[rel]),wt[rel])
                        global_rows.append(label|dict(contrast=n,n=int(valid.sum()),rmse=rms,
                                                 relative_P95=rp,log_RMSE=lr))
                        if domain=='native' and age>=504:
                            for i,v in enumerate(d):
                                mask=np.isfinite(v)
                                rms=float(np.average(v[mask]**2,weights=wt[i][mask])**.5) if mask.any() else None
                                detail.append(label|dict(contrast=n,level=i,n=int(mask.sum()),rmse=rms))
                    if age in LATE:
                        if k=='WIND_VECTOR':
                            b=diffs[1]
                            a=np.zeros_like(b)
                        else:
                            a,b=x[2:]
                        if shape is not None:
                            gate_list=height_gates
                            a,b=a[None],b[None]
                        else:
                            gate_list=gates
                        prior=len(gate_list)
                        S.gate_rows(gate_list,LATE,age,k,zone,a,b)
                        for g in gate_list[prior:]:
                            g['height_km']=shape
                            independent_gate(g,a[g['level']],b[g['level']])
                            if g['n'] and not g['passed']:
                                fails[k]+=1
                                failures_by_region[k+":"+zone]+=1
                        if shape is not None and zone=='global':
                            slopes[shape].append(S.metrics(a[0],b[0],wgt,0,True)['log_RMSE'])
    table(OUT/'factorial_contrast_metrics.csv',global_rows)
    table(OUT/'driver_seed_interaction_metrics.csv',[r for r in global_rows if r['contrast']=='interaction'])
    table(OUT/'native_layer_metrics.csv',detail)
    table(OUT/'B_native_gate_cells.csv',gates)
    table(OUT/'B_height_gate_cells.csv',height_gates)
    table(OUT/'target_day_summary.csv',[r for r in global_rows if r['hour']==504 and r['region']=='global'])
    trend={}
    for h,values in slopes.items():
        require(len(values)==25,'Frozen last 25 times')
        trend[h]=float(np.polyfit(range(25),values,1)[0]) if None not in values else None
        if trend[h] is not None:
            i=np.arange(25)-12
            require(math.isclose(trend[h],float(i@values/(i@i)),abs_tol=1e-14),'Gate slope crosscheck')
    pos=any(x is not None and x>0 for x in trend.values())
    all_valid=all(x is not None for x in trend.values())
    write_once(OUT/'independent_verification.json',dict(UTC=79,fields=FIELDS,
        experiments={a:r['run_id'] for a,r in runs.items()},interaction_identity_max_abs=es,
        all_contrasts_calculated_on_four_arm_common_mask=True,
        relative_contrast_denominator="A2 native field or A2 common-height density",
        seed_gate_reference="B1, same physical threshold formulas as V67 A1 reference",rows=len(global_rows),B_fail=dict(fails),B_fail_by_region=dict(failures_by_region),
        B_full='FAIL' if fails or pos else 'LIMITED_PASS' if all_valid else 'INCONCLUSIVE',
        B_limited_density='FAIL' if fails['DEN'] or pos else 'SUPPORTED' if all_valid else 'INCONCLUSIVE',
        B_last25_ZG_log_RMSE_slopes=trend,A_gate_unchanged=True,Swarm=0))
    figures(global_rows,runs)


def figures(rows,runs):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    f=OUT/'figures'
    f.mkdir()
    fig,ax=plt.subplots(1,2,figsize=(10,4))
    for a,h in zip(ax,(450,475)):
        for c in CONTRASTS:
            rr=[r for r in rows if r['region']=='global' and r['height_km']==h and r['contrast']==c]
            a.plot([r['hour']/24 for r in rr],[r['log_RMSE'] for r in rr],label=c)
        a.set(title=f'Internal ZG {h} km',xlabel='Days since start',ylabel='Log RMS')
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(f/'internal_height_time.png',dpi=105)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4))
    for c in CONTRASTS:
        rr=[r for r in rows if r['region']=='global' and r['height_km'] is not None and r['hour']==504 and r['contrast']==c]
        ax.plot([r['height_km'] for r in rr],[r['log_RMSE'] for r in rr],'.-',label=c)
    ax.set(xlabel='Internal height (km)',ylabel='Log RMS',title='2021-06-21 00Z four-arm contrasts')
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(f/'factorial_contrasts.png',dpi=105)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4))
    ax.bar(list(runs),[r['elapsed_s']/60 for r in runs.values()])
    ax.set(ylabel='Minutes',title='Observed CPU integration wall time')
    fig.tight_layout()
    fig.savefig(f/'walltime.png',dpi=105)
    plt.close(fig)


if __name__=='__main__':
    main()
