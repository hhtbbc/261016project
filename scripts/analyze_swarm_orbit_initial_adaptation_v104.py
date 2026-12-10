"""Score adapted t0 states without letting evaluation influence the fit."""
import csv
import json
import math

from astropy.time import Time,TimeDelta
import numpy as np

from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from analyze_swarm_density_orbit_replay_v96 import metrics
from evaluation.orbit_metrics import rac_errors
from orbit.spherical_harmonics_gravity import GM
import run_swarm_orbit_initial_adaptation_v104 as run

prior=run.prior
PAIRS=(('B1','B0'),('D1','D0'),('D1','B1'),('B1','A'),('D1','A'),('D0','B0'))


def csvread(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def elements(states):
    r=np.linalg.norm(states[:,:3],axis=1)
    energy=.5*np.sum(states[:,3:]**2,axis=1)-GM/r
    if np.any(energy>=0):
        raise ValueError('Nonelliptic osculating diagnostic')
    axis=-GM/(2*energy)
    return energy,axis,2*np.pi*np.sqrt(axis**3/GM)


def scored_date(date):
    origin=run.source_origin(date)
    source,raw=run.sources(date)
    adapted=prior.read_json(run.EX/f'{date}_adapted_initial_state.json')
    config=prior.read_json((run.ROOT/'experiments/swarm_ai_density_orbit_v102/experiment_config.json'))
    if config['RK45']!=run.SETTINGS:
        raise ValueError('Historical settings changed')
    meta=prior.read_json(run.v98.v96.EX/f'{date}_inputs.json')
    sp3=run.ROOT/meta['sp3']
    run.v98.v96.verify(sp3,meta['sp3_sha256'])
    epoch=Time(origin['t0'],scale='utc')
    actual=prior.load_sp3_reference([sp3]).take_exact(epoch+TimeDelta(run.core.OUTPUT,format='sec'))
    ref_p,ref_v=prior.transform_state(actual.positions_m,actual.velocities_m_s,actual.times,'ITRS','GCRS')
    old_resources=csvread(run.ROOT/f'results/swarm_ai_density_orbit_v{run.DATES[date]}'/'resource_usage.csv')
    resource0={r['method']:r for r in old_resources}
    local=run.RAW/date
    outputs,timeseries,budgets,initial,verify,diagnostics=[],[],[],[],{},[]
    states0={}
    for method in ('A','B0','D0','B1','D1'):
        reuse=method in ('A','B0','D0')
        path=(run.ROOT/origin['A_path'] if method=='A' else
              (raw/f'full_{method[0]}.npz' if reuse else local/f'full_{method}.npz'))
        if not path.is_file():
            continue
        receipt=origin['A_receipt'] if method=='A' else prior.read_json(path.with_suffix('.json'))
        run.v98.v96.verify(path,receipt['trajectory_SHA256'])
        with np.load(path,allow_pickle=False) as data:
            np.testing.assert_array_equal(data['seconds'],run.core.OUTPUT)
            states=data['states']
        np.testing.assert_array_equal(states[0],origin['initial'] if reuse else adapted['initial'])
        if states.shape!=(361,6) or not np.isfinite(states).all():
            raise ValueError('Invalid track')
        states0[method]=states
        e,s,rac=residuals(states,ref_p,ref_v)
        velocity_rac=rac_errors(states[:,3:]-ref_v,ref_p,ref_v)
        for row in metrics(date,method,'SGP4' if method=='A' else 'RK45',run.core.OUTPUT,e,s,rac):
            n=row['n']
            row['terminal_along_m']=float(rac[n-1,1])
            row['terminal_velocity_m_s']=float(s[n-1])
            rms=math.sqrt(math.fsum(float(a)**2 for a in e[:n])/n)
            np.testing.assert_allclose(row['RMS_m'],rms,rtol=1e-13)
            outputs.append(row)
        init_rac,init_v_rac=rac[0],velocity_rac[0]
        initial.append(dict(date=date,method=method,state_sha256=run.v98.digest(states[0]),
            R_m=init_rac[0],A_m=init_rac[1],C_m=init_rac[2],
            dVR_m_s=init_v_rac[0],dVA_m_s=init_v_rac[1],dVC_m_s=init_v_rac[2],
            initial_position_m=e[0],initial_velocity_m_s=s[0]))
        energy,axis,period=elements(states)
        for i,t in enumerate(run.core.OUTPUT):
            timeseries.append(dict(date=date,method=method,seconds=int(t),position_m=e[i],velocity_m_s=s[i],
                R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2],energy_m2_s2=energy[i],a_m=axis[i],period_s=period[i]))
        logged_rhs=0
        if method!='A':
            log=path.with_suffix('.jsonl')
            run.v98.v96.verify(log,receipt['query_log_SHA256'])
            with log.open() as handle:
                for line in handle:
                    row=json.loads(line)
                    if row['event']=='RHS_drag':
                        logged_rhs+=1
                        if not np.isfinite(row['density_kg_m3']) or row['density_kg_m3']<=0:
                            raise ValueError('Bad online density')
            if logged_rhs!=receipt['nfev']:
                raise ValueError('RHS audit count')
        verify[method]=dict(trajectory_sha256=receipt['trajectory_SHA256'],initial_receipt_matches=True,
                            exact_epochs=361,logged_positive_RHS=logged_rhs,scalar_RMS_check=True)
        if reuse:
            old=resource0[method[0]]
            wall=float(old['propagation_including_write_s'])
            worker=float(old['end_to_end_worker_s'] or wall)
            fit_time=0.
        else:
            cost=prior.read_json(run.EX/f'{date}_{method}_cost.json')
            wall=receipt['wall_s']
            worker=cost['worker_wall_s']
            fit_time=cost['adaptation_wall_s']
        budgets.append(dict(date=date,method=method,timing_scope='HISTORICAL' if reuse else 'V104_ACTUAL',
            integration_wall_s=wall,worker_wall_s=worker,adaptation_wall_s=fit_time,
            complete_method_wall_s=worker+fit_time,peak_propagation_RSS_MiB=receipt.get('peak_RSS_MiB'),
            RHS=logged_rhs))
    for method in ('B0','D0','B1','D1'):
        if method not in states0:
            continue
        target=states0[method]
        sgp4=states0['A']
        rdiff=target[:,:3]-sgp4[:,:3]
        vdiff=target[:,3:]-sgp4[:,3:]
        for hour in (0,1,3,6):
            i=hour*60
            phase=rac_errors(rdiff[i:i+1],sgp4[i:i+1,:3],sgp4[i:i+1,3:])[0]
            ee,aa,pp=elements(target[i:i+1])
            e0,a0,p0=elements(sgp4[i:i+1])
            diagnostics.append(dict(date=date,method=method,hours=hour,
                position_delta_from_SGP4_m=np.linalg.norm(rdiff[i]),
                velocity_delta_from_SGP4_m_s=np.linalg.norm(vdiff[i]),along_delta_from_SGP4_m=phase[1],
                delta_osculating_energy_m2_s2=ee[0]-e0[0],
                delta_osculating_semimajor_m=aa[0]-a0[0],delta_osculating_period_s=pp[0]-p0[0]))
    return outputs,timeseries,budgets,initial,verify,diagnostics


def contrasts(rows):
    result=[]
    for date in run.DATES:
        for hour in (1,3,6):
            cells={r['method']:r for r in rows if r['date']==date and r['hours']==hour}
            for a,b in PAIRS:
                if a not in cells or b not in cells:
                    continue
                left,right=cells[a],cells[b]
                delta=left['RMS_m']-right['RMS_m']
                result.append(dict(date=date,hours=hour,candidate=a,baseline=b,delta_RMS_m=delta,
                    gain_pct=-100*delta/right['RMS_m'],delta_terminal_m=left['terminal_m']-right['terminal_m'],
                    along_delta_RMS_m=left['A_RMS_m']-right['A_RMS_m']))
    return result


def figures(series,pairwise):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def save(fig,name):
        fig.tight_layout()
        with (run.RES/f'{name}.png').open('xb') as handle:
            fig.savefig(handle,dpi=145)
        plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(10,4),sharey=True)
    for ax,date in zip(axes,run.DATES):
        path=run.RES/f'{date}_history.csv'
        if not path.is_file():
            continue
        h=csvread(path)
        for key,label in [('direct_m','Raw initial'),('adapted_m','Adapted'),('restart_control_m','Holdout-start control')]:
            ax.plot([int(r['seconds'])/60 for r in h],[float(r[key]) if r[key] else np.nan for r in h],label=label)
        ax.axvline(-30,color='grey',ls='--')
        ax.set(title=date,xlabel='Minutes relative to t0',ylabel='SGP4 pseudo-residual (m)')
    axes[0].legend(fontsize=8)
    save(fig,'historical_fit_holdout')

    for key,name,ylabel in [('position_m','position_comparison','3D position residual (m)'),
                             ('A_m','signed_along_track','Signed along-track residual (m)')]:
        fig,axes=plt.subplots(1,2,figsize=(11,4))
        for ax,date in zip(axes,run.DATES):
            for m in dict.fromkeys(r['method'] for r in series):
                track=[r for r in series if r['date']==date and r['method']==m]
                ax.plot([r['seconds']/3600 for r in track],[r[key] for r in track],label=m)
            ax.set(title=date,xlabel='Hours since t0',ylabel=ylabel)
            ax.grid(alpha=.25)
        axes[0].legend(ncol=3,fontsize=8)
        save(fig,name)
    fig,ax=plt.subplots(figsize=(10,4))
    keys=['B1/B0','D1/D0','D1/B1','D0/B0']
    for i,date in enumerate(run.DATES):
        six={f"{r['candidate']}/{r['baseline']}":r['gain_pct'] for r in pairwise if r['hours']==6 and r['date']==date}
        ax.bar(np.arange(len(keys))+(i-.5)*.34,[six.get(k,np.nan) for k in keys],.34,label=date)
    ax.axhline(0,color='black',lw=.7)
    ax.set(xticks=np.arange(len(keys)),xticklabels=keys,ylabel='Six-hour position RMS gain (%)')
    ax.legend()
    save(fig,'initial_vs_density_gains')
    fig,axes=plt.subplots(3,2,figsize=(10,8),sharex=True)
    for j,date in enumerate(run.DATES):
        for ax,key in zip(axes[:,j],('R_m','A_m','C_m')):
            for m in dict.fromkeys(r['method'] for r in series):
                track=[r for r in series if r['date']==date and r['method']==m]
                ax.plot([r['seconds']/3600 for r in track],[r[key] for r in track],label=m)
            ax.set(ylabel=key,xlabel='Hours since t0')
        axes[0,j].set_title(date)
    axes[0,0].legend(fontsize=8,ncol=3)
    save(fig,'orbit_RAC')


if __name__=='__main__':
    prior.configure_time_data()
    all_rows,all_series,resources,initial,diag,verification=[],[],[],[],[],{}
    for day in run.DATES:
        result,data,cost,origins,audit,diagnostic=scored_date(day)
        all_rows.extend(result)
        all_series.extend(data)
        resources.extend(cost)
        initial.extend(origins)
        diag.extend(diagnostic)
        verification[day]=audit
    comparisons=contrasts(all_rows)
    for name,rows in [('orbit_horizon_metrics',all_rows),('orbit_timeseries',all_series),('resource_usage',resources),
                      ('initial_RAC',initial),('osculating_and_SGP4_delta',diag),('paired_comparison',comparisons)]:
        if rows:
            prior.table(run.RES/f'{name}.csv',rows)
    prior.dump(run.EX/'verification.json',verification)
    figures(all_series,comparisons)
