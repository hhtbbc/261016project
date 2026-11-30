"""A2/B2 driver contrast and A2/A1 seed-scale context, frozen 79 times."""
from datetime import timedelta
from pathlib import Path
import math
import os

import numpy as np
from netCDF4 import Dataset,num2date

from produce_events_v68 import SUMMER as OUT,A67,ROOT,pinned,sha,load,require,at,write_once,B_SHA
from analyze_summer_2021_v67 import S,RULES,RULE_SHA,FIELDS,T0,LATE,compare_stats
from verify_summer_spinup_add7_v50 import verified_stats
from verify_summer_seed_sensitivity_v46 import interpolate_columns
from run_native_density_baselines_v59 import table,read_csv


def read_scope():
    old=load(pinned(A67/'summer_run_receipts.json'))
    b=load(OUT/'B2_run_receipt.json')
    require(b['engineering']=='PASS' and old['A2']['run_id']=='a98db603cad34ecfb123611b10f29b6c' and
            b['input_SHA256']['input.inp']==old['A2']['input_SHA256']['input.inp'] and
            b['input_SHA256']['seed.nc']==old['A2']['input_SHA256']['seed.nc'] and
            b['model_SHA256']==old['A2']['model_SHA256'] and
            b['input_SHA256']['gpi.nc']==B_SHA!=old['A2']['input_SHA256']['gpi.nc'],'Fixed seed driver contrast')
    frozen=pinned(A67/'initial_condition_allowed_record_manifest.csv')
    policy=load(pinned(A67/'initial_condition_read_authorization.json'))
    require(sha(frozen)==policy['exact_rows_SHA256'] and policy['physics_only'] and not policy['Swarm_observations'],
            'Historical field permission')
    times=read_csv(frozen)
    bi={x['UTC']:x for x in read_csv(OUT/'B2_native_time_index.csv')}
    require(len(times)==158 and len({x['UTC'] for x in times})==79 and
            all(x['fields']==';'.join(FIELDS) for x in times),'V67 read scope')
    bound=times+[bi[t] | dict(arm='B2',directory=b['directory'],fields=';'.join(FIELDS),
                   role='SAME_YEAR_INTERNAL_PHYSICS_ONLY') for t in sorted({r['UTC'] for r in times})]
    paths={}
    exact=[]
    for row in bound:
        p=ROOT/row['directory']/row['file']
        require(p.resolve()==p and p.is_file() and p.stat().st_mode&0o777==0o400,'Sealed file')
        if p not in paths:
            paths[p]=sha(p)
        require(paths[p]==row['volume_SHA256'],'Historical or B2 volume SHA')
        ri=b['run_id'] if row['arm']=='B2' else old[row['arm']]['run_id']
        require(ri==row['run_id'],'Runtime identity')
        exact.append({k:row[k] for k in ('arm','run_id','UTC','directory','file','record','volume_SHA256','fields','role')})
    table(OUT/'allowed_record_manifest.csv',exact)
    scope=sha(OUT/'allowed_record_manifest.csv')
    write_once(OUT/'internal_read_authorization.json',dict(exact_manifest_SHA256=scope,fields=FIELDS,UTC_hours=79,
               V67_selector_sha256=sha(frozen),three_verified_arms=True,Swarm=False))
    return exact


def read_frame(row,t):
    p=ROOT/row['directory']/row['file']
    pos=int(row['record'])
    with Dataset(p) as n:
        age=n['time']
        require(num2date(age[pos],age.units).isoformat()==t.isoformat(),'Wrong UTC')
        data={}
        for k in FIELDS:
            var=n[k]
            require(var.units==('cm' if k=='ZG' else S.UNITS[k]) and
                    var.dimensions==('time','ilev' if k in ('DEN','ZG') else 'lev','lat','lon'),
                    'Schema mismatch')
            var.set_auto_maskandscale(False)
            a=np.asarray(var[pos])
            bad=abs(a)>1e30
            for tag in ('_FillValue','missing_value'):
                if tag in var.ncattrs():
                    bad|=np.isin(a,np.asarray(var.getncattr(tag),dtype=var.dtype))
            data[k]=np.where(bad,np.nan,a).astype(float)
            require(not np.isinf(data[k]).any(),'Inf field')
        grid=[np.asarray(n[k][:]) for k in ('lat','lon','ilev','lev')]
    return data,grid


def compare(a,b,c,w,var):
    floor=1e-8 if var in S.COMPOSITION else 0.
    driver=S.metrics(a,b,w,floor,var=='DEN')
    seed=S.metrics(a,c,w,floor,var=='DEN')
    compare_stats(driver,verified_stats(a,b,w,var),var)
    compare_stats(seed,verified_stats(a,c,w,var),var)
    valid=np.isfinite(a)&np.isfinite(b)&np.isfinite(c)
    xx,yy=(b-a)[valid],(c-a)[valid]
    corr=None
    if len(xx):
        wt=np.broadcast_to(w,a.shape)[valid]
        av=lambda v:float(np.average(v,weights=wt))
        m,n=av(xx),av(yy)
        den=(av((xx-m)**2)*av((yy-n)**2))**.5
        if den:
            corr=av((xx-m)*(yy-n))/den
    return driver,seed,dict(difference_pattern_weighted_r=corr,
        common_n=len(xx),driver_relative_P95=driver['relative_P95'],seed_relative_P95=seed['relative_P95'],
        driver_to_seed_P95=(driver['relative_P95']/seed['relative_P95']
            if driver['relative_P95'] is not None and seed['relative_P95'] else None),
        driver_RMSE=driver['RMSE'],seed_RMSE=seed['RMSE'],
        driver_to_seed_RMSE=(driver['RMSE']/seed['RMSE'] if driver['RMSE'] is not None and seed['RMSE'] else None),
        driver_log_RMSE=driver['log_RMSE'],seed_log_RMSE=seed['log_RMSE'])


def main():
    os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:4]))
    require(OUT.resolve()==OUT and sha(RULES)==RULE_SHA,'Frozen metric rule')
    rows=read_scope()
    rules=load(RULES)
    traces={h:{'driver':[],'seed':[]} for h in rules['common_native_ZG_heights_km']}
    full=[]; pairs=[]; layers=[]
    for t in sorted({r['UTC'] for r in rows}):
        date=at(t)
        age=int((date-T0).total_seconds()/3600)
        items={r['arm']:read_frame(r,date) for r in rows if r['UTC']==t}
        a,b,c=[items[k][0] for k in ('A2','B2','A1')]
        grid=items['A2'][1]
        require(all(np.array_equal(x,y) for k in ('B2','A1') for x,y in zip(grid,items[k][1])),
                'Three-arm common native grid')
        lat=grid[0]
        w=np.cos(np.deg2rad(lat))
        a['WIND_VECTOR']=np.zeros_like(a['UN'])
        for y in (b,c):
            y['WIND_VECTOR']=np.hypot(y['UN']-a['UN'],y['VN']-a['VN'])
        for region,(lo,hi) in rules['latitude_regions'].items():
            m=(lat>=lo)&(lat<=hi)
            wt=w[None,m,None]
            for k in (*FIELDS,'WIND_VECTOR'):
                x,y,z=(arm[k][:,m] for arm in (a,b,c))
                driver,seed,rel=compare(x,y,z,wt,k)
                units='cm' if k=='ZG' else S.UNITS[k]
                identity=dict(UTC=t,hour=age,variable=k,units=units,region=region,height_km='')
                full.append(identity | driver)
                pairs.append(identity | rel)
                if age>=504:
                    for j,(u,v,q) in enumerate(zip(x,y,z)):
                        l0=S.metrics(u,v,wt[0],1e-8 if k in S.COMPOSITION else 0,k=='DEN')
                        l1=S.metrics(u,q,wt[0],1e-8 if k in S.COMPOSITION else 0,k=='DEN')
                        layers.append(identity|dict(ilev_or_lev=j,driver_P95=l0['relative_P95'],
                                                   seed_P95=l1['relative_P95'],driver_RMSE=l0['RMSE'],
                                                   seed_RMSE=l1['RMSE']))
            for h in traces:
                originals=[S.interpolation(h,r['ZG'],r['DEN'])[m] for r in (a,b,c)]
                other=[interpolate_columns(r,h)[m] for r in (a,b,c)]
                require(all(np.allclose(x,y,rtol=2e-12,atol=1e-30,equal_nan=True) for x,y in zip(originals,other)),
                        'Independent internal height interpolation')
                driver,seed,rel=compare(*originals,wt[0],'DEN')
                identity=dict(UTC=t,hour=age,variable='DEN',units='g/cm3',region=region,height_km=h)
                full.append(identity | driver)
                pairs.append(identity | rel)
                if age in LATE and region=='global':
                    traces[h]['driver'].append(driver['log_RMSE'])
                    traces[h]['seed'].append(seed['log_RMSE'])
    for n,value in [('driver_sensitivity_metrics.csv',full),('driver_vs_seed_sensitivity.csv',pairs),('native_layer_metrics.csv',layers)]:
        table(OUT/n,value)
    slopes={h:{kind:float(np.polyfit(range(25),v,1)[0]) if len(v)==25 and None not in v else None
               for kind,v in q.items()} for h,q in traces.items()}
    focus=[r for r in pairs if r['hour']==504 and r['region']=='global']
    table(OUT/'target_day_summary.csv',focus)
    write_once(OUT/'independent_verification.json',dict(fixed_seed=True,same_A2_deck=True,
                exact_UTC_count=79,native_rows_independently_recomputed=len(full),
                hours_from_start_OLS_last25=slopes,role='DRIVER_SENSITIVITY_ONLY',
                Swarm_reads=0,full_factorial_identifiable=False,unchanged_V67_science_FAIL=True))
    plots(pairs,focus)
    print('B2_DRIVER_COMPARISON_COMPLETE',flush=True)


def plots(pairs,focus):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    folder=OUT/'figures'
    folder.mkdir()

    def save(f,name):
        f.tight_layout()
        f.savefig(folder/f'{name}.png',dpi=110,bbox_inches='tight')
        plt.close(f)

    fig,ax=plt.subplots(1,2,figsize=(10,4))
    for axis,height in zip(ax,('',475)):
        r=[x for x in pairs if x['region']=='global' and x['variable']=='DEN' and x['height_km']==height]
        for name in ('driver','seed'):
            axis.plot([x['hour']/24 for x in r], [100*x[name+'_relative_P95'] for x in r],label=name)
        axis.set(xlabel='Days since cold start',ylabel='Area weighted DEN P95 relative (%)',
                 title='Native pressure interfaces' if height=='' else 'Internal ZG 475 km')
        axis.legend()
    save(fig,'driver_seed_density_time')
    a=ROOT/load(pinned(A67/'summer_run_receipts.json'))['A2']['directory']/'gpi.nc'
    b=OUT/'data_local/gpi.nc'
    fig,axes=plt.subplots(2,1,figsize=(8,5),sharex=True)
    with Dataset(a) as cold,Dataset(b) as warm:
        require(np.array_equal(cold['year_day'][:],warm['year_day'][:]) and
                np.array_equal(cold['kp'][:],warm['kp'][:]),'Common Kp nodes')
        days=warm['year_day'][:]%1000
        for axis,name in zip(axes,('f107d','f107a')):
            axis.plot(days,warm[name][:]-cold[name][:],'.-')
            axis.set(ylabel=name.upper()+' B minus A (sfu)')
    axes[-1].set(xlabel='2021 day of year')
    fig.suptitle('2021 frozen candidate B2 versus A2 | daily forcing nodes')
    save(fig,'AB_gpi_driver_differences')
    r=[x for x in focus if x['height_km']!='']
    fig,ax=plt.subplots(figsize=(7,4))
    for n in ('driver','seed'):
        ax.plot([x['height_km'] for x in r],[100*x[n+'_relative_P95'] for x in r],'.-',label=n)
    ax.set(xlabel='Internal height (km)',ylabel='Target-day density relative P95 (%)')
    ax.legend()
    save(fig,'internal_height_contrast')
    r=[x for x in focus if x['height_km']=='' and x['driver_to_seed_RMSE'] is not None]
    fig,ax=plt.subplots(figsize=(8,4))
    ax.bar([x['variable'] for x in r],[x['driver_to_seed_RMSE'] for x in r])
    ax.axhline(1,color='gray')
    ax.set(ylabel='Driver/seed area-weighted RMSE',title='2021-06-21 00Z, V51/V67 fields')
    ax.tick_params(axis='x',rotation=20)
    save(fig,'driver_to_seed_field_scale')


if __name__=='__main__':
    main()
