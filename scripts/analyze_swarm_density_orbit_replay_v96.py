"""Read existing V96 tracks, verify replay and score common native SP3 epochs."""
from hashlib import sha256

import numpy as np

import analyze_swarm_density_orbit_replay_v95 as prior_audit
import run_swarm_density_orbit_replay_v96 as run
from run_swarm_density_orbit_replay_v95 import (
    Time, TimeDelta, configure_time_data, dump, load_sp3_reference, read_json, table, transform_state,
)
from evaluation.orbit_metrics import rac_errors, summarize_errors
from evaluation.swarm_density_comparison import compare_density

SEC=np.arange(0,run.DURATION+1,60)


def metrics(date, method, phase, t, errors, speed, rac):
    rows=[]
    for hours in (1,3,6):
        n=int(np.searchsorted(t,hours*3600,side='right'))
        e=errors[:n]
        rows.append(dict(date=date,method=method,solver=phase,hours=hours,n=n,
            RMS_m=prior_audit.rms(e),MAE_m=float(e.mean()),P95_m=float(np.percentile(e,95)),
            max_m=float(e.max()),terminal_m=float(e[-1]),velocity_RMS_m_s=prior_audit.rms(speed[:n]),
            R_RMS_m=prior_audit.rms(rac[:n,0]),A_RMS_m=prior_audit.rms(rac[:n,1]),
            C_RMS_m=prior_audit.rms(rac[:n,2])))
    return rows


def analyze_date(date):
    root=run.RAW/date
    metadata=read_json(run.EX/f'{date}_inputs.json')
    sp3=run.ROOT/metadata['sp3']
    run.verify(sp3,metadata['sp3_sha256'])
    run.verify(sp3.with_suffix('.HDR'),metadata['hdr_sha256'])
    path=run.ROOT/metadata['nodes']
    run.verify(path,metadata['nodes_SHA256'])
    with np.load(path,allow_pickle=False) as cache:
        nodes={key:cache[key] for key in cache.files}
    valid=nodes['valid']
    index={int(i):n for n,i in enumerate(nodes['ids'])}
    expected=Time(metadata['epoch'],scale='utc')+TimeDelta(SEC,format='sec')
    ref=load_sp3_reference([sp3]).take_exact(expected)
    pos,vel=transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    er=pos/np.linalg.norm(pos,axis=1)[:,None]
    ec=np.cross(pos,vel)
    ec/=np.linalg.norm(ec,axis=1)[:,None]
    rows,series,drag,resources,checks,trajectories=[],[],[],[],[],{}
    for phase in ('full','dop853'):
        for method in run.PRIMARY:
            prefix=root/f'{phase}_{method}'
            if not prefix.with_suffix('.json').is_file():
                continue
            receipt=read_json(prefix.with_suffix('.json'))
            run.verify(prefix.with_suffix('.npz'),receipt['trajectory_SHA256'])
            run.verify(prefix.with_suffix('.jsonl'),receipt['query_log_SHA256'])
            with np.load(prefix.with_suffix('.npz'),allow_pickle=False) as file:
                state=file['states']
                drag_values=file['drag']
                np.testing.assert_array_equal(file['seconds'],SEC)
                assert len(file['internal'])-1==receipt['accepted_steps']
            digest=sha256(state[0].astype('<f8').tobytes()).hexdigest()
            assert digest==metadata['initial_SHA256']
            np.testing.assert_array_equal(state[0],metadata['common_initial_vector'])
            difference=state[:,:3]-pos
            error=np.linalg.norm(difference,axis=1)
            speed=np.linalg.norm(state[:,3:]-vel,axis=1)
            rac=rac_errors(difference,pos,vel)
            independently=np.column_stack([(difference*axis).sum(axis=1) for axis in (er,np.cross(ec,er),ec)])
            np.testing.assert_allclose(rac,independently,rtol=1e-12,atol=2e-10)
            stats=summarize_errors(difference,rac)
            np.testing.assert_allclose(stats['rmse_3d_m'],prior_audit.rms(error),rtol=1e-13)
            rows.extend(metrics(date,method,phase,SEC,error,speed,rac))
            resources.append(dict(date=date,**receipt))
            trajectories[phase,method]=state
            old_dir=prior_audit.RAW
            prior_audit.RAW=root
            try:
                audit=prior_audit.audit_queries(method,phase,receipt,nodes,valid,index,len(SEC))
            finally:
                prior_audit.RAW=old_dir
            checks.append(dict(date=date,phase=phase,**audit))
            if phase=='full':
                for i,s in enumerate(SEC):
                    series.append(dict(date=date,method=method,seconds=s,error_m=error[i],velocity_error_m_s=speed[i],
                                       R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2]))
                acceleration=drag_values[:,2]
                accumulated=np.r_[0,np.cumsum(np.diff(SEC)*(acceleration[:-1]+acceleration[1:])/2)]
                for i,(s,rho,acc,relative) in enumerate(drag_values):
                    drag.append(dict(date=date,method=method,seconds=s,rho_kg_m3=rho,drag_m_s2=acc,
                                     relative_speed_m_s=relative,integrated_drag_norm_m_s=accumulated[i]))
    eligible=valid&(nodes['seconds']>=0)&(nodes['seconds']<=run.DURATION)
    density=dict(date=date,**compare_density(nodes['msise00'][eligible],nodes['obs'][eligible]))
    density['E3_node_residual']='zero by construction; not an independent validation'
    return rows,series,drag,resources,checks,trajectories,density


def comparison(rows):
    values={(row['date'],row['solver'],row['method'],row['hours']):row for row in rows}
    effects=[]
    for date,phase,method,hours in values:
        if method!='E3':
            continue
        for baseline in ('E1R','E1'):
            key=(date,phase,baseline,hours)
            if key not in values:
                continue
            a,b=values[key],values[date,phase,'E3',hours]
            effects.append(dict(date=date,solver=phase,hours=hours,baseline=baseline,method='E3',
                baseline_RMS_m=a['RMS_m'],method_RMS_m=b['RMS_m'],
                improvement_pct=100*(a['RMS_m']-b['RMS_m'])/a['RMS_m'] if a['RMS_m'] else None,
                along_track_RMS_change_m=b['A_RMS_m']-a['A_RMS_m'],
                endpoint_change_m=b['terminal_m']-a['terminal_m']))
    return effects


def dop_report(tracks):
    methods=run.REPEAT
    if not all((phase,method) in tracks for phase in ('full','dop853') for method in methods):
        return dict(status='NOT_COMPLETED')
    peak=lambda vector:float(np.linalg.norm(vector,axis=1).max())
    d={m:peak((tracks['full',m]-tracks['dop853',m])[:,:3]) for m in methods}
    e3,e1r=methods
    short=tracks['full',e3][:,:3]-tracks['full',e1r][:,:3]
    high=tracks['dop853',e3][:,:3]-tracks['dop853',e1r][:,:3]
    difference=peak(short-high)
    response=peak(high)
    return dict(status='COMPLETE',max_RK45_DOP853_position_difference_m=d,
        paired_difference_m=difference,paired_DOP853_response_m=response,
        paired_fraction=difference/response,passes_V95_threshold=max(d.values())<=.02 and difference<=.01*response)


def main():
    configure_time_data()
    rows,series,drag,resources,checks,densities=[],[],[],[],[],[]
    for date in (run.MARCH,run.JAN):
        if not (run.EX/f'{date}_inputs.json').is_file():
            continue
        r,s,d,i,q,paths,den=analyze_date(date)
        rows.extend(r);series.extend(s);drag.extend(d);resources.extend(i);checks.extend(q);densities.append(den)
        if date==run.MARCH:
            dump(run.EX/'march_long_dop853.json',dop_report(paths))
    for name,data in [('orbit_horizon_metrics',rows),('orbit_error_timeseries',series),('drag_output_samples',drag),
                      ('propagation_resource_usage',resources),('density_query_audit',checks),
                      ('orbit_improvement',comparison(rows)),('density_node_metrics',densities)]:
        if data:
            table(run.RES/f'{name}.csv',data)
    paired=[]
    m={(r['date'],r['method'],r['seconds']):r for r in drag}
    for (date,method,seconds),a in m.items():
        if method!='E1R' or (date,'E3',seconds) not in m:
            continue
        b=m[date,'E3',seconds]
        paired.append(dict(date=date,seconds=seconds,E1R_density_kg_m3=a['rho_kg_m3'],E3_density_kg_m3=b['rho_kg_m3'],
            density_relative_pct=100*(b['rho_kg_m3']/a['rho_kg_m3']-1),drag_delta_m_s2=b['drag_m_s2']-a['drag_m_s2'],
            integrated_drag_norm_delta_m_s=b['integrated_drag_norm_m_s']-a['integrated_drag_norm_m_s']))
    if paired:
        table(run.RES/'paired_density_drag.csv',paired)
    dump(run.EX/'independent_verification.json',dict(status='PASS',tracks_verified=len(resources),
        initial_hash_and_native_UTC=True,RAC_scalar_recalculation=True,drag_and_brackets_recalculated=True,
        forecast_validation=False))
    plots(series,paired)
    print(f'Verified {len(resources)} completed trajectories and {len(rows)} prefix metric rows')


def plots(series,paired):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    for date in sorted({r['date'] for r in series}):
        subset=[r for r in series if r['date']==date]
        pairs=[r for r in paired if r['date']==date]
        fig,axes=plt.subplots(4,1,sharex=True,figsize=(9,9),layout='constrained')
        for ax,(key,label) in zip(axes,[('error_m','3D residual (m)'),('R_m','R (m)'),('A_m','A (m)'),('C_m','C (m)')]):
            for method in run.PRIMARY:
                vals=[r for r in subset if r['method']==method]
                if vals:
                    ax.plot([r['seconds']/3600 for r in vals],[r[key] for r in vals],label=method)
            ax.set_ylabel(label)
            ax.grid(alpha=.22)
        axes[0].legend()
        axes[-1].set_xlabel('Hours')
        fig.suptitle(date+' | SP3-referenced PROVISIONAL / HINDCAST')
        fig.savefig(run.RES/f'{date}_orbit.png',dpi=145)
        plt.close(fig)
        if not pairs:
            continue
        fig,axes=plt.subplots(4,1,sharex=True,figsize=(9,9),layout='constrained')
        t=[r['seconds']/3600 for r in pairs]
        for method in ('E1R','E3'):
            axes[0].plot(t,[r[f'{method}_density_kg_m3'] for r in pairs],label=method)
        axes[0].set_ylabel('Density (kg/m³)')
        axes[0].legend()
        axes[1].plot(t,[r['density_relative_pct'] for r in pairs])
        axes[1].set_ylabel('E3 / E1R − 1 (%)')
        axes[2].plot(t,[r['drag_delta_m_s2'] for r in pairs])
        axes[2].set_ylabel('Drag norm Δ (m/s²)')
        axes[3].plot(t,[r['integrated_drag_norm_delta_m_s'] for r in pairs])
        axes[3].set_ylabel('Integrated drag norm Δ (m/s)')
        axes[3].set_xlabel('Hours')
        for ax in axes:
            ax.grid(alpha=.22)
        fig.suptitle(date+' | ALONG-TRACK REPLAY / HINDCAST')
        fig.savefig(run.RES/f'{date}_density_drag.png',dpi=145)
        plt.close(fig)


if __name__=='__main__':
    main()
