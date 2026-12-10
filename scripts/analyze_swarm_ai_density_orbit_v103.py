"""Second-window scoring plus signed initial-state diagnostics from saved tracks."""
import csv

from astropy.time import Time, TimeDelta
import numpy as np

import analyze_swarm_ai_density_orbit_v102 as scoring
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
import run_swarm_ai_density_orbit_v103 as run

prior=run.prior
V102_DIR=run.ROOT/'experiments/swarm_ai_density_orbit_v102'
V102_RES=run.ROOT/'results/swarm_ai_density_orbit_v102'


def rows(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def mean_rms(values):
    return float(np.sqrt(np.mean(np.sum(values**2,axis=-1))))


def gain(delta,baseline):
    return -100*delta/baseline if baseline else None


def cross_dates():
    output=[]
    candidates=[('V102','2023-03-24',V102_RES),('V103',run.DAY,run.RES)]
    for tag,date,directory in candidates:
        orbit=rows(directory/'orbit_horizon_metrics.csv')
        density=rows(directory/'density_horizon_metrics.csv')
        for hour in (1,3,6):
            tracks={r['method']:r for r in orbit if int(r['hours'])==hour}
            densities={r['method']:r for r in density if int(r['hours'])==hour and r['mask']=='common'}
            for a,b in scoring.PAIRS:
                if a not in tracks or b not in tracks:
                    continue
                metrics={}
                for field,name in [('RMS_m','orbit'),('terminal_m','terminal'),('A_RMS_m','along_track')]:
                    base=float(tracks[b][field])
                    delta=float(tracks[a][field])-base
                    metrics.update({f'{name}_delta_m':delta,f'{name}_gain_pct':gain(delta,base)})
                density_pair=all(m in densities and densities[m]['RMSE'] for m in (a,b))
                base=float(densities[b]['RMSE']) if density_pair else None
                delta=float(densities[a]['RMSE'])-base if density_pair else None
                output.append(dict(version=tag,date=date,hours=hour,candidate=a,baseline=b,**metrics,
                                   density_delta_kg_m3=delta,density_gain_pct=gain(delta,base)))
    prior.table(run.RES/'cross_date_comparison.csv',output)
    return output


def squared_terms(error,displacement):
    cross=2.*np.einsum('ij,ij->i',error,displacement)
    square=np.einsum('ij,ij->i',displacement,displacement)
    actual=np.sum((error+displacement)**2,axis=1)-np.sum(error**2,axis=1)
    np.testing.assert_allclose(actual,cross+square,rtol=1e-8,atol=2e-8)
    return float(cross.mean()),float(square.mean()),float(actual.mean())


def read_track(path,expected=None):
    if expected:
        run.v98.v96.verify(path,expected)
    with np.load(path,allow_pickle=False) as data:
        np.testing.assert_array_equal(data['seconds'],run.core.OUTPUT)
        states=data['states']
    if states.shape!=(361,6) or not np.isfinite(states).all():
        raise ValueError(f'Invalid historical state array {path.name}')
    return states


def comparison_receipt(version,folder,new_folder,date):
    historical=prior.read_json(folder/'experiment_config.json')
    current=prior.read_json(new_folder/'experiment_config.json')
    saved=next(row for row in rows(folder/'source_asset_manifest.csv')
               if row['path'].endswith(f'{date}_Direct.npz'))
    field=prior.read_json(new_folder/'D_field.json')
    old_fit=prior.read_json(folder/'frozen_calibration_parameters.json')
    new_fit=prior.read_json(new_folder/'calibration_freeze_receipt.json')
    methods=prior.read_json(new_folder/'common_initial.json')
    model=historical['config_SHA256']
    if (model!=prior.sha(prior.H6) or historical.get('RK45_Tight',historical.get('tight'))!=current['RK45']
            or historical['aero']!={'m_kg':400,'Cd':2.2,'A_m2':1,'wind':'zero ITRS'}
            or methods['t0']!=date+'T06:59:52'):
        raise ValueError(f'{version} force, solver, aero or epoch deviates')
    np.testing.assert_allclose(old_fit['coefficients']['F']['applied_multiplier'],new_fit['scale'],rtol=1e-13)
    if saved['sha256']!=field['prediction_sha256']:
        raise ValueError('Direct forecast identity mismatch')
    return dict(H6_sha256=model,RK45=historical['tight'],aero=historical['aero'],
        cached_Direct_sha256=saved['sha256'],calibration_multiplier=new_fit['scale'],
        interpolation='Same existing FourCastDENDensity and provisional coordinate A',
        evaluation='Exact 361 SP3 P/V; cumulative prefixes independently recomputed',
        differences=['SP3 vs TLE instantaneous initial state','driver wrapper and audit code, same AI density class',
                     'TLE worker serializes prepared density field before initialization (SI roundtrip)'],
        scope='Offline comparison of existing archived trajectories, no tuning or causal attribution beyond matched inputs')


def initial_state_diagnostics():
    comparisons,terms,series,initial_gaps=[],[],[],[]
    evidence={}
    for date,history_version,new_version,new_folder,new_raw in [
            (run.DAY,91,103,run.EX,run.RAW),
            ('2023-03-24',92,102,V102_DIR,run.ROOT/'data/raw/swarm_ai_density_orbit_v102')]:
        label=f'end_to_end_orbit_prediction_v{history_version}'
        folder=run.ROOT/'experiments'/label
        raw=run.ROOT/'data/raw'/label
        local=prior.read_json(folder/'independent_verification.json').get('local_artifact_SHA256',{})
        historical_paths=[raw/f'{m}_trajectory_local.npz' for m in 'EF']
        new_paths=[new_raw/f'full_{m}.npz' for m in 'DE']
        if not all(p.is_file() for p in new_paths):
            evidence[date]=dict(status='TLE_PAIRED_TRAJECTORIES_UNAVAILABLE')
            continue
        info=comparison_receipt(history_version,folder,new_folder,date)
        histories=[read_track(p,local.get(str(p.relative_to(run.ROOT)))) for p in historical_paths] if all(
            p.is_file() for p in historical_paths) else None
        now=[read_track(p,prior.read_json(p.with_suffix('.json'))['trajectory_SHA256']) for p in new_paths]
        if histories:
            for path in historical_paths:
                info[path.name]=dict(sha256=prior.sha(path),historical_Sha_anchored=str(path.relative_to(run.ROOT)) in local)
        evidence[date]=info
        origin=prior.read_json(new_folder/'common_initial.json')
        meta=prior.read_json(run.v98.v96.EX/f'{date}_inputs.json')
        sp3=run.ROOT/meta['sp3']
        run.v98.v96.verify(sp3,meta['sp3_sha256'])
        epoch=Time(origin['t0'],scale='utc')
        ref=prior.load_sp3_reference([sp3]).take_exact(epoch+TimeDelta(run.core.OUTPUT,format='sec'))
        p,v=prior.transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
        if histories is not None:
            gap=now[0][0]-histories[0][0]
            initial_gaps.append(dict(date=date,TLE_minus_SP3_dX_m=gap[0],TLE_minus_SP3_dY_m=gap[1],
                TLE_minus_SP3_dZ_m=gap[2],position_norm_m=np.linalg.norm(gap[:3]),
                TLE_minus_SP3_dVX_m_s=gap[3],TLE_minus_SP3_dVY_m_s=gap[4],TLE_minus_SP3_dVZ_m_s=gap[5],
                velocity_norm_m_s=np.linalg.norm(gap[3:])))
        for version,kind,pair in [(history_version,'SP3',histories),(new_version,'TLE',now)]:
            if pair is None:
                historical_metrics=rows(run.ROOT/'results'/label/'orbit_error_metrics.csv')
                record={r['method']:r for r in historical_metrics}
                first,second=map(lambda m:float(record[m]['RMS_m']),'EF')
                comparisons.append(dict(date=date,version=version,initial=kind,hours=6,
                    original_RMS_m=first,corrected_RMS_m=second,delta_RMS_m=second-first,
                    gain_pct=gain(second-first,first),original_terminal_m=float(record['E']['terminal_m']),
                    corrected_terminal_m=float(record['F']['terminal_m']),initial_position_error_m=None,
                    initial_velocity_error_m_s=None,terminal_along_raw_m=None,terminal_along_corrected_m=None,
                    signed_along_mean_raw_m=None,signed_along_mean_corrected_m=None,
                    correction_displacement_RMS_m=None,terminal_correction_displacement_m=None))
                info['historical_raw_trajectories_available']=False
                continue
            first,second=pair
            np.testing.assert_array_equal(first[0],second[0])
            origin_sha=(prior.read_json(folder/'common_initial_state_receipt.json')['initial_vector_SHA256']
                        if kind=='SP3' else origin['initial_sha256'])
            if run.v98.digest(first[0])!=origin_sha:
                raise ValueError('Saved shared state does not match receipt')
            raw_error,raw_speed,rac0=residuals(first,p,v)
            corrected_error,_,rac1=residuals(second,p,v)
            shift=second[:,:3]-first[:,:3]
            residual=first[:,:3]-p
            for i,t in enumerate(run.core.OUTPUT):
                series.append(dict(date=date,version=version,initial=kind,s=int(t),
                                  along_raw_m=rac0[i,1],along_corrected_m=rac1[i,1],
                                  along_shift_m=rac1[i,1]-rac0[i,1],displacement_m=np.linalg.norm(shift[i])))
            for hour in (1,3,6):
                n=hour*60+1
                base=float(np.sqrt(np.mean(raw_error[:n]**2)))
                after=float(np.sqrt(np.mean(corrected_error[:n]**2)))
                if kind=='SP3' and hour==6:
                    summary={row['method']:float(row['RMS_m']) for row in rows(run.ROOT/'results'/label/'orbit_error_metrics.csv')}
                    np.testing.assert_allclose([base,after],[summary['E'],summary['F']],rtol=1e-12)
                cross,square,delta=squared_terms(residual[:n],shift[:n])
                rac_shift=rac1[:n]-rac0[:n]
                contributions=2.*np.mean(rac0[:n]*rac_shift,axis=0)
                np.testing.assert_allclose(cross,contributions.sum(),rtol=1e-10,atol=1e-8)
                terms.append(dict(date=date,version=version,initial=kind,hours=hour,
                    cross_m2=cross,displacement_squared_m2=square,delta_mean_square_m2=delta,
                    radial_cross_m2=contributions[0],along_cross_m2=contributions[1],normal_cross_m2=contributions[2]))
                comparisons.append(dict(date=date,version=version,initial=kind,hours=hour,
                    original_RMS_m=base,corrected_RMS_m=after,delta_RMS_m=after-base,gain_pct=gain(after-base,base),
                    original_terminal_m=raw_error[n-1],corrected_terminal_m=corrected_error[n-1],
                    initial_position_error_m=raw_error[0],initial_velocity_error_m_s=raw_speed[0],
                    terminal_along_raw_m=rac0[n-1,1],terminal_along_corrected_m=rac1[n-1,1],
                    signed_along_mean_raw_m=rac0[:n,1].mean(),signed_along_mean_corrected_m=rac1[:n,1].mean(),
                    correction_displacement_RMS_m=mean_rms(shift[:n]),
                    terminal_correction_displacement_m=np.linalg.norm(shift[n-1])))
    for key,data in [('initial_state_comparison',comparisons),('correction_error_decomposition',terms),
                     ('signed_along_correction_timeseries',series),('initial_state_gaps',initial_gaps)]:
        if data:
            prior.table(run.RES/f'{key}.csv',data)
    prior.dump(run.EX/'initial_state_diagnostic_receipt.json',evidence)
    return series


def plot_cross(comparisons,series):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    selection=[r for r in comparisons if r['hours']==6 and r['baseline']!='A']
    keys=list(dict.fromkeys(f"{r['candidate']}/{r['baseline']}" for r in selection))
    if keys:
        fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True)
        for i,(version,date) in enumerate([('V102','Mar 24'),('V103','Jan 4')]):
            subset={f"{r['candidate']}/{r['baseline']}":r for r in selection if r['version']==version}
            for ax,field in zip(axes,('density_gain_pct','orbit_gain_pct')):
                bars=[subset.get(k,{}).get(field) for k in keys]
                ax.bar(np.arange(len(keys))+(i-.5)*.32,[np.nan if x is None else x for x in bars],.32,label=date)
                ax.axhline(0,color='black',lw=.7)
        axes[0].set(ylabel='Density RMSE gain (%)')
        axes[1].set(xticks=np.arange(len(keys)),xticklabels=keys,ylabel='Orbit RMS gain (%)')
        axes[0].legend()
        fig.suptitle('Six-hour matched gains | Conditional hindcast')
        fig.tight_layout()
        with (run.RES/'cross_date_gains.png').open('xb') as handle:
            fig.savefig(handle,dpi=150)
        plt.close(fig)
    if series:
        fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=True)
        for ax,(date,kind) in zip(axes.flat,[(d,k) for d in (run.DAY,'2023-03-24') for k in ('SP3','TLE')]):
            subset=[r for r in series if r['date']==date and r['initial']==kind]
            for key,label in [('along_raw_m','Direct'),('along_corrected_m','Corrected')]:
                ax.plot([r['s']/3600 for r in subset],[r[key] for r in subset],label=label)
            ax.set(title=f'{date} | {kind} initial state',xlabel='Hours from t0',ylabel='Signed along-track error (m)')
        axes[0,0].legend()
        fig.tight_layout()
        with (run.RES/'signed_along_initial_comparison.png').open('xb') as handle:
            fig.savefig(handle,dpi=150)
        plt.close(fig)


def plot_window(orbit,density,series,densities,resources):
    """January plot labels; all scoring remains in the unchanged V102 kernel."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def save(fig,name):
        fig.tight_layout()
        with (run.RES/f'{name}.png').open('xb') as handle:
            fig.savefig(handle,dpi=145)
        plt.close(fig)

    labels=dict(A='SGP4',B='MSISE-00',C='TIE-GCM persistence',D='Direct',E='Direct + Swarm')
    fig,ax=plt.subplots(figsize=(10,4))
    hours=[r['hours'] for r in densities]
    ax.plot(hours,[r['observed'] for r in densities],label='Swarm DNSAPOD',color='black')
    for method in (m for m in 'BCDE' if m in densities[0]):
        ax.plot(hours,[r[method] for r in densities],label=labels[method],lw=1)
    ax.set(xlabel='Hours from t0',ylabel='Density (kg/m³)',title=f'{run.DAY} | Conditional density evaluation')
    ax.legend(ncol=3)
    save(fig,'density_comparison')
    fig,axes=plt.subplots(2,2,figsize=(10,7),sharex=True)
    for method in dict.fromkeys(r['method'] for r in series):
        track=[r for r in series if r['method']==method]
        for ax,key in zip(axes.flat,('position_m','R_m','A_m','C_m')):
            ax.plot([r['seconds']/3600 for r in track],[r[key] for r in track],label=labels[method])
            ax.set(xlabel='Hours from t0',ylabel=key.replace('_m',' (m)'))
            ax.grid(alpha=.2)
    axes[0,0].legend(fontsize=8,ncol=2)
    fig.suptitle(f'{run.DAY} | Common TLE state | Conditional SP3 residuals')
    save(fig,'orbit_3d_RAC')


if __name__=='__main__':
    run.bind()
    prior.configure_time_data()
    scoring.plots=plot_window
    kernel_orbit_results=scoring.orbit_results

    def january_orbit_results(origin):
        result=kernel_orbit_results(origin)
        for row in result[2]:
            if row['time_kind']=='V102_ACTUAL':
                row['time_kind']='V103_ACTUAL'
        return result

    scoring.orbit_results=january_orbit_results
    scoring.analyze()
    comparisons=cross_dates()
    series=initial_state_diagnostics()
    plot_cross(comparisons,series)
