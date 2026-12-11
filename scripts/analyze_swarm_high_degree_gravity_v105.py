"""Score saved trajectories and isolate static-gravity increments on B40 states."""
import math
import json

from astropy.time import Time, TimeDelta
import numpy as np

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_density_orbit_replay_v97 import hill_response
from analyze_swarm_orbit_initial_adaptation_v104 import csvread
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from evaluation.orbit_metrics import rac_errors
from orbit.spherical_harmonics_gravity import GM
import run_swarm_high_degree_gravity_v105 as run

prior = run.prior


def load(path, receipt, initial):
    run.history.v98.v96.verify(path, receipt['trajectory_SHA256'])
    with np.load(path, allow_pickle=False) as track:
        np.testing.assert_array_equal(track['seconds'], run.core.OUTPUT)
        states = track['states']
    np.testing.assert_array_equal(states[0], initial)
    if states.shape!=(361,6) or not np.isfinite(states).all():
        raise ValueError('Invalid trajectory')
    return states


def score(date, degree, coefficients):
    origin, states40, receipt40 = run.baseline(date)
    method = f'B{degree}'
    if not (run.EX/f'{date}_propagation.json').is_file():
        print(f'{date} has no completed high-degree propagation receipt',flush=True)
        return None
    high_receipt = prior.read_json(run.EX/f'{date}_propagation.json')
    high_path = run.RAW/date/f'full_{method}.npz'
    high = load(high_path, high_receipt, origin['initial'])
    sat = load(run.ROOT/origin['A_path'], origin['A_receipt'], origin['initial'])
    log = high_path.with_suffix('.jsonl')
    run.history.v98.v96.verify(log, high_receipt['query_log_SHA256'])
    with log.open() as handle:
        queries = [line for line in handle if '"event": "RHS_drag"' in line]
    rho = np.array([json.loads(line)['density_kg_m3'] for line in queries])
    if len(rho)!=high_receipt['nfev'] or not np.isfinite(rho).all() or not (rho>0).all():
        raise ValueError('Invalid RHS density audit')
    meta = prior.read_json(run.history.v98.v96.EX/f'{date}_inputs.json')
    sp3 = run.ROOT/meta['sp3']
    run.history.v98.v96.verify(sp3,meta['sp3_sha256'])
    run.history.v98.v96.verify(sp3.with_suffix('.HDR'),meta['hdr_sha256'])
    epoch = Time(origin['t0'], scale='utc')
    t = run.core.OUTPUT
    reference = prior.load_sp3_reference([sp3]).take_exact(epoch+TimeDelta(t,format='sec'))
    pos, vel = prior.transform_state(reference.positions_m,reference.velocities_m_s,reference.times,'ITRS','GCRS')
    rows, series = [], []
    models = {'A':sat,'B40':states40,method:high}
    for label, states in models.items():
        residual, speed, rac = residuals(states,pos,vel)
        for row in metrics(date,label,'SGP4' if label=='A' else 'RK45',t,residual,speed,rac):
            n=row['n']
            row.update(terminal_along_m=rac[n-1,1],terminal_velocity_m_s=speed[n-1])
            independent=math.sqrt(math.fsum(float(p)**2 for p in residual[:n])/n)
            np.testing.assert_allclose(independent,row['RMS_m'],rtol=1e-14)
            rows.append(row)
        for i, seconds in enumerate(t):
            series.append(dict(date=date,method=label,seconds=seconds,position_residual_m=residual[i],
                R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2],velocity_residual_m_s=speed[i]))
    gains=[]
    for horizon in (1,3,6):
        row={x['method']:x for x in rows if x['hours']==horizon}
        for base in ('A','B40'):
            x,y=row[method],row[base]
            delta=y['RMS_m']-x['RMS_m']
            gains.append(dict(date=date,hours=horizon,candidate=method,baseline=base,
                RMS_improvement_m=delta,gain_pct=100*delta/y['RMS_m'],terminal_improvement_m=y['terminal_m']-x['terminal_m'],
                along_RMS_improvement_m=y['A_RMS_m']-x['A_RMS_m']))

    frame = prior.EarthFixedFrame(epoch)
    fields={n:run.HighDegreeEarthGravity(n,n,coefficients,run.LIBRARY) for n in sorted({40,60,degree})}
    difference=rac_errors(high[:,:3]-states40[:,:3],states40[:,:3],states40[:,3:])
    acceleration,budget=[],[]
    static={n:[] for n in fields}
    for seconds, state in zip(t,states40):
        _, r, _, matrix=frame.state_to_itrs(seconds,state[:3],state[3:])
        for n, field in fields.items():
            static[n].append(matrix.T@field.acceleration_itrs(r))
    for n in fields:
        if n==40:
            continue
        delta=np.asarray(static[n])-static[40]
        rac=rac_errors(delta,states40[:,:3],states40[:,3:])
        mag=np.linalg.norm(delta,axis=1)
        hill,_=hill_response(t,rac,np.sqrt(GM/np.mean(np.linalg.norm(states40[:,:3],axis=1))**3))
        frequencies=np.fft.rfftfreq(len(t),d=60.)
        power=np.abs(np.fft.rfft((rac[:,1]-rac[:,1].mean())*np.hanning(len(t))))**2
        strongest=1+np.argmax(power[1:])
        budget.append(dict(date=date,degree=n,RMS_m_s2=np.sqrt(np.mean(mag**2)),P95_m_s2=np.percentile(mag,95),
            max_m_s2=mag.max(),R_RMS_m_s2=np.sqrt(np.mean(rac[:,0]**2)),A_RMS_m_s2=np.sqrt(np.mean(rac[:,1]**2)),
            C_RMS_m_s2=np.sqrt(np.mean(rac[:,2]**2)),dominant_along_fft_bin_min=1./(60*frequencies[strongest]),
            Hill_terminal_A_m=hill[-1,1],actual_terminal_A_m=difference[-1,1] if n==degree else None,
            actual_RMS_displacement_m=np.sqrt(np.mean(np.sum(difference**2,axis=1))) if n==degree else None,
            actual_max_displacement_m=np.linalg.norm(difference,axis=1).max() if n==degree else None))
        for i,seconds in enumerate(t):
            acceleration.append(dict(date=date,degree=n,seconds=seconds,delta_magnitude_m_s2=mag[i],
                a40_X_m_s2=static[40][i][0],a40_Y_m_s2=static[40][i][1],a40_Z_m_s2=static[40][i][2],
                a_high_X_m_s2=static[n][i][0],a_high_Y_m_s2=static[n][i][1],a_high_Z_m_s2=static[n][i][2],
                delta_R_m_s2=rac[i,0],delta_A_m_s2=rac[i,1],delta_C_m_s2=rac[i,2],Hill_A_m=hill[i,1],
                actual_3D_delta_m=np.linalg.norm(difference[i]) if n==degree else None,
                actual_A_delta_m=difference[i,1] if n==degree else None))
    legacy=csvread(run.ROOT/f'results/swarm_ai_density_orbit_v{run.history.DATES[date]}'/'resource_usage.csv')
    costs=[]
    for row in legacy:
        if row['method'] in ('A','B'):
            costs.append(dict(date=date,method='A' if row['method']=='A' else 'B40',scope='historical',
                integration_s=row['propagation_including_write_s'],wall_s=row['end_to_end_worker_s'] or row['propagation_including_write_s'],
                peak_RSS_MiB=row['peak_RSS_MiB'],RHS=row['RHS'],gravity_mean_s=None,gravity_P95_s=None,
                density_mean_s=row['query_avg_s'],density_P95_s=row['query_p95_s'],load_average=None,
                coefficient_setup_s=None))
    costs.append(dict(date=date,method=method,scope='V105 concurrent workers',
        integration_s=high_receipt['wall_s'],wall_s=high_receipt['worker_wall_s'],
        peak_RSS_MiB=high_receipt['peak_RSS_MiB'],RHS=high_receipt['nfev'],
        gravity_mean_s=high_receipt['gravity']['mean_s'],gravity_P95_s=high_receipt['gravity']['P95_s'],
        density_mean_s=high_receipt['density']['mean_s'],density_P95_s=high_receipt['density']['P95_s'],
        load_average=high_receipt['load_average_at_finish'],coefficient_setup_s=high_receipt['coefficient_setup_wall_s']))
    verify=dict(initial_sha256=origin['initial_sha256'],common_epochs=len(t),all_initial_states_match=True,
        SP3_sha256=meta['sp3_sha256'],B40_sha256=receipt40['trajectory_SHA256'],
        high_sha256=high_receipt['trajectory_SHA256'],valid_rhs_density_queries=len(rho),independent_scalar_RMS=True)
    return dict(orbit_horizon_metrics=rows,orbit_timeseries=series,paired_comparison=gains,
                common_state_acceleration=acceleration,common_state_summary=budget,resource_usage=costs),verify


def figures(rows, degree):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def save(fig,name):
        fig.tight_layout()
        with (run.RES/f'{name}.png').open('xb') as handle:
            fig.savefig(handle,dpi=135)
        plt.close(fig)

    for variable, name, label in [('position_residual_m','position_residual','3D SP3 residual (m)'),
                                  ('A_m','signed_along_track','Signed along-track SP3 residual (m)'),
                                  ('delta_magnitude_m_s2','acceleration_increment','Static gravity increment (m/s²)')]:
        figure, axes = plt.subplots(1,2,figsize=(10,3.6))
        for ax, date in zip(axes,run.DATES):
            source = rows['common_state_acceleration' if name=='acceleration_increment' else 'orbit_timeseries']
            group='degree' if name=='acceleration_increment' else 'method'
            for method in dict.fromkeys(x[group] for x in source if x['date']==date):
                data=[x for x in source if x['date']==date and x[group]==method]
                ax.plot([x['seconds']/3600 for x in data],[x[variable] for x in data],label=str(method))
            ax.set(title=date,xlabel='Hours since t0',ylabel=label)
            ax.grid(alpha=.25)
        if axes[0].lines:
            axes[0].legend()
        save(figure,name)
    figure,axes=plt.subplots(1,2,figsize=(9,3.7))
    gains=[x for x in rows['paired_comparison'] if x['hours']==6 and x['baseline']=='B40']
    axes[0].bar([x['date'] for x in gains],[x['RMS_improvement_m'] for x in gains])
    axes[0].set_ylabel('6 h RMS improvement vs B40 (m)')
    costs=[x for x in rows['resource_usage'] if x['method']!='A']
    for index,method in enumerate(('B40',f'B{degree}')):
        data={x['date']:x for x in costs if x['method']==method}
        axes[1].bar(np.arange(len(run.DATES))+(index-.5)*.35,
                    [float(data[d]['wall_s']) if d in data else np.nan for d in run.DATES],.35,label=method)
    axes[1].set(xticks=np.arange(len(run.DATES)),xticklabels=run.DATES,ylabel='Worker wall time (s)')
    axes[1].legend()
    save(figure,'accuracy_cost')


if __name__=='__main__':
    prior.configure_time_data()
    _,coefficients=run.assets()
    degree=prior.read_json(run.EX/'gravity_validation.json')['degree']
    tables={}
    verified={}
    for day in run.DATES:
        evaluated=score(day,degree,coefficients)
        if evaluated:
            result,verified[day]=evaluated
            for name,rows in result.items():
                tables.setdefault(name,[]).extend(rows)
    if not tables:
        raise ValueError('No completed high-degree trajectory available')
    for name,rows in tables.items():
        prior.table(run.RES/f'{name}.csv',rows)
    prior.dump(run.EX/'verification.json',verified)
    figures(tables,degree)
