"""Verify frozen consumption and score V102 Earth-fixed density and SP3 orbits."""
import csv
import json
import math
import time

from astropy.time import Time
import cdflib
import numpy as np

import run_swarm_ai_density_orbit_v102 as run
import prepare_swarm_ai_fields_v102 as fields
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from analyze_swarm_density_orbit_replay_v96 import metrics
from evaluation.swarm_density_comparison import compare_density, paired_valid_mask

prior=run.prior
PAIRS=('CB','DC','DB','ED','EB','DA','EA')


def audit_queries(method,record):
    path=run.RAW/f'full_{method}.jsonl'
    run.v98.v96.verify(path,record['query_log_SHA256'])
    rhs,queries=0,0
    ranges=[]
    scale=1. if method!='E' else prior.read_json(run.EX/'calibration_freeze_receipt.json')['scale']
    with path.open() as handle:
        for line in handle:
            row=json.loads(line)
            if row['event']=='RHS_drag':
                if row['density_kg_m3']<=0 or not np.isfinite(row['density_kg_m3']):
                    raise ValueError('Invalid density on accepted RHS')
                rhs+=1
                ranges.append(row['density_kg_m3'])
            elif row['event']=='V102_density':
                stencil=row['stencil']
                if not row['valid'] or row['rho_kg_m3']<=0 or row['scale']!=scale:
                    raise ValueError('Invalid online or scaled result')
                if method=='C':
                    if (stencil['snapshot']!=fields.AUTHOR_TIME+'.000' or len(stencil['corners'])!=4
                            or len(stencil['vertical_brackets'])!=4):
                        raise ValueError('Physical snapshot scope violation')
                elif (len(stencil['columns'])!=8 or stencil['height_source']!=fields.HEIGHT_SOURCE
                      or stencil['prediction_SHA256']!=fields.DIRECT_SHA or stencil['future_reference_ZG_used']
                      or any(utc not in {t+'.000' for t in fields.EPOCHS} for utc in stencil['time_utc'])):
                    raise ValueError('Direct prediction stencil contract mismatch')
                queries+=1
    if rhs!=record['nfev'] or queries!=(0 if method=='B' else rhs+len(run.OUTPUT)):
        raise ValueError('Density query audit count mismatch')
    return dict(RHS=rhs,model_specific_log_count=queries,all_density_calls=rhs+len(run.OUTPUT),
                min_RHS_density=min(ranges),max_RHS_density=max(ranges))


def orbit_results(origin):
    ref=run.reference(Time(run.T0,scale='utc'))
    p,v=prior.transform_state(ref.positions_m[::6],ref.velocities_m_s[::6],ref.times[::6],'ITRS','GCRS')
    rows,series,resources,statuses=[],[],[],[]
    verify={}
    for method in run.METHODS:
        path=run.ROOT/origin['A_path'] if method=='A' else run.RAW/f'full_{method}.npz'
        if not path.is_file():
            failure=run.RAW/f'{method}_failure.txt'
            statuses.append(dict(method=method,status='FAILED_OR_NOT_RUN',
                                 evidence=str(failure.relative_to(run.ROOT)) if failure.is_file() else None))
            continue
        record=origin['A_receipt'] if method=='A' else prior.read_json(path.with_suffix('.json'))
        run.v98.v96.verify(path,record['trajectory_SHA256'])
        with np.load(path,allow_pickle=False) as data:
            states=data['states']
            np.testing.assert_array_equal(data['seconds'],run.OUTPUT)
        np.testing.assert_array_equal(states[0],origin['initial'])
        if states.shape!=(361,6) or not np.isfinite(states).all():
            raise ValueError('Incomplete trajectory')
        error,speed,rac=residuals(states,p,v)
        results=metrics(run.DAY,method,'SGP4' if method=='A' else 'RK45',run.OUTPUT,error,speed,rac)
        for row in results:
            n=row['n']
            row['terminal_velocity_m_s']=float(speed[n-1])
            for key,data in zip(('RMS_m','velocity_RMS_m_s','R_RMS_m','A_RMS_m','C_RMS_m'),(error,speed,*rac.T)):
                ref_value=math.sqrt(math.fsum(float(x)**2 for x in data[:n])/n)
                np.testing.assert_allclose(row[key],ref_value,rtol=1e-13)
            rows.append(row)
        if method=='A' and origin['A_mode']=='REUSED_V98':
            with (run.v98.RES/'orbit_horizon_metrics.csv').open() as handle:
                cached=[row for row in csv.DictReader(handle) if row['date']==run.DAY and row['method']=='A']
            np.testing.assert_allclose([r['RMS_m'] for r in results],[float(r['RMS_m']) for r in cached],rtol=1e-13)
        for index,t in enumerate(run.OUTPUT):
            series.append(dict(method=method,seconds=int(t),position_m=error[index],velocity_m_s=speed[index],
                 R_m=rac[index,0],A_m=rac[index,1],C_m=rac[index,2]))
        audit=audit_queries(method,record) if method!='A' else dict(RHS=0,all_density_calls=0)
        verify[method]=dict(initial_sha256=run.v98.digest(states[0]),trajectory_sha256=record['trajectory_SHA256'],
                            exact_SP3_epochs=len(states),scalar_RMS_check=True,**audit)
        timing=prior.read_json(run.EX/f'{method}_performance.json') if method!='A' else {}
        resources.append(dict(method=method,time_kind=origin['A_mode'] if method=='A' else 'V102_ACTUAL',
            propagation_including_write_s=record['wall_s'],end_to_end_worker_s=timing.get('end_to_end_wall_s'),
            field_load_and_init_s=timing.get('field_load_and_init_s'),query_avg_s=timing.get('mean_s'),
            query_p95_s=timing.get('p95_s'),RHS=audit['RHS'],queries=audit['all_density_calls'],
            peak_RSS_MiB=record.get('peak_RSS_MiB'),trajectory_bytes=path.stat().st_size,
            audit_log_bytes=path.with_suffix('.jsonl').stat().st_size if method!='A' else None))
        statuses.append(dict(method=method,status=origin['A_mode'] if method=='A' else 'COMPLETE_CONDITIONAL',
                             evidence=str(path.relative_to(run.ROOT))))
    return rows,series,resources,statuses,verify


def evaluation_label_slice():
    first,stop=840,1560
    with cdflib.CDF(run.CDF) as data:
        ts=cdflib.cdfepoch.to_datetime(data.varget('time',startrec=first,endrec=stop-1))
        np.testing.assert_array_equal(ts,np.datetime64(run.DAY+'T07:00:00')+
                                      np.arange(720)*np.timedelta64(30,'s'))
        if not (ts[0]>=np.datetime64(run.T0) and ts[-1]<np.datetime64(run.END)):
            raise ValueError('Evaluation window violates cutoff')
        with run.CDF.open('rb',buffering=0) as handle:
            density,reads=fields.bounded_density(data,handle,first,stop,(first,stop))
        values={name:data.varget(name,startrec=first,endrec=stop-1)
                for name in ('longitude','latitude','altitude','validity_flag')}
    return (np.arange(first,stop),ts,dict(values,density=density)),reads


def density_results(origin):
    available={}
    for method in 'CD':
        if (run.EX/f'{method}_field.json').is_file():
            available[method]=fields.load_field(method)[0]
    freeze=run.EX/'calibration_freeze_receipt.json'
    frozen=prior.read_json(freeze) if freeze.is_file() else None
    if frozen:
        run.v98.v96.verify(run.RES/'calibration_history.csv',frozen['calibration_history_sha256'])
        if frozen['future_label_reads']!=0 or frozen['cutoff']!=run.T0:
            raise ValueError('Historical calibration gate not passed')
    elif 'D' in available and (run.RAW/'full_E.npz').is_file():
        raise ValueError('Cannot evaluate E without immutable calibration')
    anchored=['common_initial.json','experiment_config.json']+[f'{m}_field.json' for m in available]
    if frozen:
        anchored.append(freeze.name)
    anchors={name:prior.sha(run.EX/name) for name in anchored}
    prior.dump(run.EX/'evaluation_input_seal.json',dict(sha256=anchors,forecast_fixed=True,
                    calibration_E_enabled=frozen is not None))
    run.v98.v96.verify(run.CDF,prior.APPROVED[run.CDF])
    record,reads=evaluation_label_slice()
    ids,ts,values=record
    quality,queries=fields.v91.rows_and_queries(record)
    observed=values['density']
    providers={'B':run.physical_baseline(origin),
               **{method:fields.AuditedProvider(field,lambda row:None,1.) for method,field in available.items()}}
    predicted={m:np.array([fields.v91.observed_density(q,p) if good else np.nan for q,good in zip(queries,quality)])
               for m,p in providers.items()}
    if frozen and 'D' in predicted:
        predicted['E']=predicted['D']*frozen['scale']
    for name,sha in anchors.items():
        run.v98.v96.verify(run.EX/name,sha)
    common=paired_valid_mask(quality,*predicted.values())
    elapsed=(ts-np.datetime64(run.T0))/np.timedelta64(1,'h')
    rows=[]
    for method,value in predicted.items():
        own=paired_valid_mask(quality,value)
        for hours in (1,3,6):
            window=elapsed<=hours
            eligible=int((window&quality).sum())
            for k,mask in [('own',own),('common',common)]:
                valid=mask&window
                row=compare_density(value[valid],observed[valid])
                if valid.any():
                    scalar=math.sqrt(math.fsum((float(a)-float(b))**2
                         for a,b in zip(value[valid],observed[valid]))/int(valid.sum()))
                    np.testing.assert_allclose(row['RMSE'],scalar,rtol=1e-13)
                rows.append(dict(method=method,hours=hours,mask=k,eligible=eligible,
                                 coverage=int(valid.sum())/eligible if eligible else None,**row))
    series=[dict(record=int(i),utc=str(t),hours=float(h),observed=y,quality=bool(good),common=bool(shared),
                  **{m:value[k] for m,value in predicted.items()})
            for k,(i,t,h,y,good,shared) in enumerate(zip(ids,ts,elapsed,observed,quality,common))]
    return rows,series,dict(DNSAPOD_eval_byte_ranges=reads,quality=int(quality.sum()),
                            common=int(common.sum()),bounds=[840,1560],forecast_identity_verified=True)


def compare(orbit,density):
    results=[]
    for hours in (1,3,6):
        positions={r['method']:r for r in orbit if r['hours']==hours}
        atmospheric={r['method']:r for r in density if r['hours']==hours and r['mask']=='common'}
        for method,baseline in PAIRS:
            if method not in positions or baseline not in positions:
                continue
            candidate,ref=positions[method],positions[baseline]
            def gain(a,b):
                return None if a is None or b is None or b<=0 else 100*(b-a)/b
            results.append(dict(hours=hours,candidate=method,baseline=baseline,
                position_gain_pct=gain(candidate['RMS_m'],ref['RMS_m']),
                terminal_gain_pct=gain(candidate['terminal_m'],ref['terminal_m']),
                along_track_RMS_gain_pct=gain(candidate['A_RMS_m'],ref['A_RMS_m']),
                density_RMSE_gain_pct=gain(atmospheric.get(method,{}).get('RMSE'),
                                         atmospheric.get(baseline,{}).get('RMSE')),
                density_log_RMS_gain_pct=gain(atmospheric.get(method,{}).get('log_RMS'),
                                             atmospheric.get(baseline,{}).get('log_RMS'))))
    return results


def plots(orbit,density,series,densities,resources):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    methods={row['method']:row for row in orbit if row['hours']==6}
    labels=dict(A='SGP4',B='MSISE-00',C='TIE-GCM persistence',D='Direct',E='Direct + Swarm')
    def save(fig,name):
        fig.tight_layout()
        with (run.RES/f'{name}.png').open('xb') as handle:
            fig.savefig(handle,dpi=145)
        plt.close(fig)

    fig,ax=plt.subplots(figsize=(10,4))
    ax.plot([r['hours'] for r in densities],[r['observed'] for r in densities],label='Swarm DNSAPOD',lw=1.4,color='black')
    for method in sorted(set(densities[0])&set('BCDE')):
        ax.plot([r['hours'] for r in densities],[r[method] for r in densities],label=labels[method],lw=1)
    ax.set(xlabel='Hours from t0',ylabel='Density (kg/m³)',title='2023-03-24 | Conditional density evaluation')
    ax.legend(ncol=3)
    save(fig,'density_comparison')

    fig,ax=plt.subplots(figsize=(10,4))
    for method in methods:
        track=[r for r in series if r['method']==method]
        ax.plot([r['seconds']/3600 for r in track],[r['position_m'] for r in track],label=labels[method])
    ax.set(xlabel='Hours from t0',ylabel='Position residual (m)',title='2023-03-24 | Common TLE initial state')
    ax.legend(ncol=3)
    save(fig,'orbit_position')

    fig,ax=plt.subplots(figsize=(9,4))
    groups=np.arange(len(methods))
    for i,kind in enumerate('RAC'):
        ax.bar(groups+.25*(i-1),[r[f'{kind}_RMS_m'] for r in methods.values()],.25,label=kind)
    ax.set(xticks=groups,xticklabels=list(methods),ylabel='RMS (m)',title='Six-hour SP3 RAC residuals')
    ax.legend()
    save(fig,'orbit_RAC')

    fig,axes=plt.subplots(1,2,figsize=(10,4))
    base=methods.get('B',next(iter(methods.values())))['RMS_m']
    axes[0].bar(list(methods),[100*(base-r['RMS_m'])/base for r in methods.values()])
    axes[0].set(ylabel='RMS gain (%)',title='Six-hour gain versus B')
    axes[1].bar([r['method'] for r in resources],[r['propagation_including_write_s'] for r in resources])
    axes[1].set(yscale='log',ylabel='Propagation wall seconds (log)',title='SGP4 historical, RK45 measured')
    save(fig,'accuracy_and_cost')


def verify_asset_receipt():
    path=run.EX/'asset_receipt.json'
    if not path.exists():
        names=('experiment_config.json','common_initial.json','C_field.json','D_field.json',
               'input_availability.json','calibration_freeze_receipt.json','D_numerical_check.json')
        run.v98.v96.verify(run.CDF,prior.APPROVED[run.CDF])
        prior.dump(path,dict(receipts={name:prior.sha(run.EX/name) for name in names if (run.EX/name).exists()},
                   CDF_path=str(run.CDF.relative_to(run.ROOT)),CDF_sha256=prior.APPROVED[run.CDF],
                   full_file_verification_mode='opaque SHA256 bytes; decoded history and evaluation ranges separately enforced',
                   raw_inputs_retained=True))
    for name,sha in prior.read_json(path)['receipts'].items():
        run.v98.v96.verify(run.EX/name,sha)


def analyze():
    started=time.perf_counter()
    verify_asset_receipt()
    origin=prior.read_json(run.EX/'common_initial.json')
    orbit,series,resources,status,verification=orbit_results(origin)
    density,density_series,seal=density_results(origin)
    comparisons=compare(orbit,density)
    output_started=time.perf_counter()
    for folder,name,rows in [(run.RES,'orbit_horizon_metrics',orbit),(run.RES,'orbit_timeseries',series),
                             (run.RES,'density_horizon_metrics',density),(run.RES,'density_timeseries',density_series),
                             (run.RES,'paired_comparison',comparisons),(run.RES,'resource_usage',resources),
                             (run.EX,'method_status',status)]:
        if rows:
            prior.table(folder/f'{name}.csv',rows)
    prior.dump(run.EX/'verification.json',dict(orbit=verification,density=seal))
    plots(orbit,density,series,density_series,resources)
    ended=time.perf_counter()
    prior.dump(run.EX/'analysis_cost.json',dict(analysis_and_output_wall_s=ended-started,
                                               evaluation_report_output_wall_s=ended-output_started))


if __name__=='__main__':
    prior.configure_time_data()
    analyze()
