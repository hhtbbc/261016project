"""Independent post-propagation DNSAPOD and final SP3 scoring."""
import csv
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from astropy.time import Time,TimeDelta

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_initial_state_comparison_v106 import initial_error
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from analyze_swarm_historical_fast_orbit_v112 import gain
from evaluation.orbit_metrics import rac_errors
from evaluation.swarm_density_comparison import compare_density
from run_swarm_density_initial_increment_v113 import CDF,EX,RAW,RES,ROOT,T0,core,prior,inherit,prediction_pairs


def historical_summary():
    inventory=[
        ('V98','swarm_sgp4_rk45_comparison_v98','B','MSISE-00', 'TLE','propagation_resources.csv','wall_s'),
        ('V100','swarm_3d_density_orbit_v100','B','MSISE-00', 'TLE','resource_usage.csv','propagation_wall_s'),
        ('V100','swarm_3d_density_orbit_v100','C','TIE-GCM S7 Persistence','TLE','resource_usage.csv','propagation_wall_s'),
        ('V102','swarm_ai_density_orbit_v102','B','MSISE-00','TLE','resource_usage.csv','propagation_including_write_s'),
        ('V102','swarm_ai_density_orbit_v102','E','Direct with DNSAPOD','TLE','resource_usage.csv','propagation_including_write_s'),
        ('V103','swarm_ai_density_orbit_v103','B','MSISE-00','TLE','resource_usage.csv','propagation_including_write_s'),
        ('V103','swarm_ai_density_orbit_v103','E','Direct with DNSAPOD','TLE','resource_usage.csv','propagation_including_write_s'),
        ('V106','swarm_initial_state_comparison_v106','B0','MSISE-00','TLE; reused V102/V103','resource_usage.csv','propagation_s'),
        ('V106','swarm_initial_state_comparison_v106','B2','MSISE-00','SP3 oracle; unequal initial state','resource_usage.csv','propagation_s')]
    rows=[]
    for ver,folder,method,density,initial,cost_file,cost_field in inventory:
        folder=ROOT/'results'/folder
        with (folder/'orbit_horizon_metrics.csv').open() as f:
            values={(r['date'],r['method']):r for r in csv.DictReader(f) if r['hours']=='6'}
        with (folder/cost_file).open() as f:
            costs={(r.get('date'),r['method']):r[cost_field] for r in csv.DictReader(f)}
        for date,m in values:
            if m!=method:
                continue
            row=values[date,m]
            sgp=values[date,'A']
            rows.append(dict(version=ver,date=date,window_key=date,method=m,density=density,initial=initial,
                comparison='oracle diagnostic' if ver=='V106' and m=='B2' else 'same-TLE historical comparison',
                availability='AVAILABILITY_UNVERIFIED / HISTORICAL',configuration=f'{ver} source protocol; not pooled',
                RMS_m=float(row['RMS_m']),terminal_m=float(row['terminal_m']),
                sgp4_RMS_m=float(sgp['RMS_m']),sgp4_terminal_m=float(sgp['terminal_m']),
                runtime_s=costs.get((date,m),costs.get((None,m))),timing_field=cost_field,
                note='Window overlaps V98/V102/V103/V106 where date matches'))
    with (prior.RES/'metrics.csv').open() as f:
        data={r['method']:r for r in csv.DictReader(f) if r['hours']=='6'}
    with (prior.RES/'resources.csv').open() as f:
        cost={r['method']:r for r in csv.DictReader(f)}
    for m in ('B0','B3'):
        r=data[m]
        rows.append(dict(version='V112',date=r['date'],window_key=r['date'],method=m,density='MSISE-00' if m=='B0' else 'internal SGP4',
            initial='TLE',comparison='same-TLE historical comparison',availability='AVAILABILITY_UNVERIFIED / HISTORICAL',
            configuration='V112 compiled H6, RK45 Tight for B0; not pooled',RMS_m=float(r['RMS_m']),
            terminal_m=float(r['terminal_m']),sgp4_RMS_m=float(data['B3']['RMS_m']),
            sgp4_terminal_m=float(data['B3']['terminal_m']),runtime_s=cost[m]['method_total_wall_s'],
            timing_field='method_total_wall_s',note='V113 reuses this window'))
    for row in rows:
        row.update(RMS_vs_SGP4='lower' if row['RMS_m']<row['sgp4_RMS_m'] else
                   ('higher' if row['RMS_m']>row['sgp4_RMS_m'] else 'equal'),
                   terminal_vs_SGP4='lower' if row['terminal_m']<row['sgp4_terminal_m'] else
                   ('higher' if row['terminal_m']>row['sgp4_terminal_m'] else 'equal'))
    output=RES/'historical_comparisons.csv'
    if output.exists():
        with output.open() as file:
            expected=[{k:str(v) if v is not None else '' for k,v in row.items()} for row in rows]
            if list(csv.DictReader(file)) != expected:
                raise ValueError('Saved historical synthesis differs from source metrics')
    else:
        core.table(output,rows)


def chart(series,scores,density,cost):
    colors=dict(B0='#315d9b',B3='#916638',B4='#168365')
    def done(fig,name):
        fig.tight_layout()
        fig.savefig(RES/(name+'.png'),dpi=130)
        plt.close(fig)
    elapsed=prior.SECONDS/3600
    fig,ax=plt.subplots(figsize=(8,3.8))
    for m,(e,_,_) in series.items():
        ax.plot(elapsed,e,label=m,color=colors[m])
    ax.set(xlabel='Hours after origin',ylabel='3D position error (m)')
    ax.legend()
    done(fig,'position_error')
    fig,ax=plt.subplots(figsize=(7.5,3.8))
    for m in series:
        rows=[r for r in scores if r['method']==m]
        ax.plot([r['hours'] for r in rows],[r['RMS_m'] for r in rows],'-o',label=m,color=colors[m])
    ax.set(xlabel='Hours after origin',ylabel='Cumulative RMS (m)',xticks=[1,3,6])
    ax.legend()
    done(fig,'horizon_rms')
    fig,axes=plt.subplots(1,2,figsize=(8,3.8))
    for field,label,ax in zip(('RMS_m','terminal_m'),('Six-hour cumulative RMS (m)','Six-hour terminal error (m)'),axes):
        for r in scores:
            if r['hours']==6:
                ax.bar(r['method'],r[field],color=colors[r['method']])
        ax.set_ylabel(label)
    done(fig,'rms_and_terminal')
    fig,axes=plt.subplots(3,1,sharex=True,figsize=(8,6))
    for i,ax in enumerate(axes):
        for m,(_,_,rac) in series.items():
            ax.plot(elapsed,rac[:,i],color=colors[m],label=m)
        ax.set_ylabel(('Radial (m)','Signed along-track (m)','Cross-track (m)')[i])
        ax.axhline(0,color='grey',linewidth=.5)
    axes[0].legend()
    axes[-1].set_xlabel('Hours after origin')
    done(fig,'signed_rac')
    hrs,obs,base,adj=density
    fig,ax=plt.subplots(figsize=(9,3.7))
    for data,label,col in ((obs,'DNSAPOD','#333333'),(base,'MSIS','#315d9b'),(adj,'Adjusted','#168365')):
        ax.plot(hrs,np.asarray(data)*1e12,label=label,color=col,alpha=.8)
    ax.set(xlabel='Hours after origin',ylabel='Density (10⁻¹² kg m⁻³)')
    ax.legend()
    done(fig,'density_holdout')
    fig,ax=plt.subplots(figsize=(7.5,3.8))
    for r in scores:
        if r['hours']==6:
            m=r['method']
            seconds=cost[m]
            ax.scatter(seconds,r['RMS_m'],color=colors[m],label=m)
    ax.set(xlabel='Method wall time (s, log scale)',ylabel='Six-hour cumulative RMS (m)',xscale='log')
    ax.legend()
    done(fig,'accuracy_cost')


def main():
    start=time.perf_counter()
    cfg,assets=inherit()
    frozen_path=EX/'calibration_freeze.json'
    frozen=core.read_json(frozen_path)
    b4=core.read_json(EX/'B4_run.json')
    if (core.sha(RAW/'full_B4.npz')!=b4['trajectory_SHA256'] or core.sha(frozen_path)!=b4['calibration_sha256']
            or frozen['inherited_sha256']!=assets or core.sha(CDF)!=frozen['product']['cdf_sha256']):
        raise ValueError('Post-propagation asset verification failed')
    with np.load(RAW/'calibration_samples.npz',allow_pickle=False) as old:
        if core.sha(RAW/'calibration_samples.npz')!=frozen['sample_sha256']:
            raise ValueError('Calibration pairs changed')
        subset=old['paired']
        np.testing.assert_allclose(np.exp(.5*np.median(np.log(old['observed'][subset]/old['background'][subset]))),
                                   frozen['multiplier'],rtol=1e-14)
    protocol=core.read_json(EX/'protocol.json')
    if core.sha(EX/'protocol.json')!=frozen['protocol_sha256']:
        raise ValueError('Protocol changed')
    utc,obs,bg,valid,access,_=prediction_pairs(cfg,T0,protocol['end'],history=False)
    valid &= np.isfinite(bg)&(bg>0)
    if not np.any(valid):
        raise ValueError('No valid density labels for independent score')
    corr=bg*frozen['multiplier']
    core.dump(EX/'evaluation_access.json',dict(access,frozen_calibration_sha256=core.sha(frozen_path),
                                              frozen_trajectory_sha256=b4['trajectory_SHA256']))
    density=[]
    for name,values in [('MSIS',bg),('corrected',corr)]:
        density.append(dict(method=name,**compare_density(values[valid],obs[valid]),
                            nominal=len(obs),coverage=float(valid.mean())))
    core.table(RES/'density_metrics.csv',density)
    hrs=(utc-utc[0])/np.timedelta64(1,'h')+float((utc[0]-np.datetime64(T0.rstrip('Z')))/np.timedelta64(1,'h'))
    selected=np.flatnonzero(valid)
    core.table(RES/'density_pairs.csv',[dict(utc=str(utc[i]),hours=float(hrs[i]),observed=obs[i],MSIS=bg[i],
                                             corrected=corr[i]) for i in selected])

    ref=ROOT/cfg['reference']
    for path in (ref,ref.with_suffix('.HDR')):
        if core.sha(path)!=cfg['assets'][str(path.relative_to(ROOT))]:
            raise ValueError('Reference changed')
    epoch=Time(cfg['t0'],scale='utc')
    times=epoch+TimeDelta(prior.SECONDS,format='sec')
    ref_data=core.load_sp3_reference([ref]).take_exact(times)
    p,v=core.transform_state(ref_data.positions_m,ref_data.velocities_m_s,times,'ITRS','GCRS')
    series,tracks,cost,scores=[],{},[],[]
    curves={}
    for method in ('B0','B3','B4'):
        folder=RAW if method=='B4' else prior.RAW
        method_ex=EX if method=='B4' else prior.EX
        receipt=core.read_json(method_ex/f'{method}_run.json')
        track=folder/f'full_{method}.npz'
        if core.sha(track)!=receipt['trajectory_SHA256']:
            raise ValueError('Scoring trajectory changed')
        with np.load(track,allow_pickle=False) as payload:
            state=payload['states']
            np.testing.assert_array_equal(payload['seconds'],prior.SECONDS)
            if method!='B3':
                tracks[method+'_drag']=payload['drag']
        np.testing.assert_allclose(state[0],cfg['GCRS_si'],rtol=0,atol=1e-8)
        tracks[method]=state
        e,s,rac=residuals(state,p,v)
        np.testing.assert_allclose(rac,rac_errors(state[:,:3]-p,p,v),atol=1e-9,rtol=0)
        curves[method]=(e,s,rac)
        metrics_rows=metrics('2026-06-21',method,'SGP4' if method=='B3' else 'RK45',prior.SECONDS,e,s,rac)
        for r in metrics_rows:
            n=r['n']
            np.testing.assert_allclose(r['RMS_m'],np.sqrt(np.sum((state[:n,:3]-p[:n])**2)/n),rtol=1e-14)
            r.update(terminal_signed_A_m=float(rac[n-1,1]),initial_position_m=float(e[0]),initial_velocity_m_s=float(s[0]))
        scores.extend(metrics_rows)
        series.extend(dict(method=method,seconds=int(sec),position_error_m=e[i],velocity_error_m_s=s[i],
            R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2]) for i,sec in enumerate(prior.SECONDS))
        cost.append(dict(method=method,reused=method!='B4',RHS=receipt['nfev'],
            rhs_density_queries=receipt['successful_rhs_density_queries'],output_density_queries=receipt['output_density_queries'],
            peak_RSS_MiB=receipt['peak_RSS_MiB'],integration_s=receipt.get('integration_s',receipt.get('sgp4_only_s')),
            worker_s=receipt['worker_wall_s'],preparation_s=receipt.get('preparation_s',receipt.get('method_preparation_s')),
            method_wall_s=receipt['wall_s'],calibration_preparation_s=frozen['preparation_wall_s'] if method=='B4' else None,
            density_read_s=core.read_json(EX/'calibration_access.json')['read_and_coordinates_s'] if method=='B4' else None,
            coefficient_compute_s=frozen['coefficient_compute_s'] if method=='B4' else None,
            initial_conversion_s=0 if method=='B4' else None,initial_continuation_s=0 if method=='B4' else None,
            output_post_integrator_s=receipt.get('output_and_logging_overhead_s')))
    lookup={(r['method'],r['hours']):r['RMS_m'] for r in scores}
    for r in scores:
        r.update(gain_vs_B0_pct=gain(lookup['B0',r['hours']],r['RMS_m']),
                 gain_vs_B3_pct=gain(lookup['B3',r['hours']],r['RMS_m']))
    core.table(RES/'orbit_metrics.csv',scores)
    core.table(RES/'orbit_rac_series.csv',series)
    core.table(RES/'resources.csv',cost)
    delta=rac_errors(tracks['B4'][:,:3]-tracks['B0'][:,:3],p,v)
    for method in ('B0','B4'):
        file=(prior.RAW if method=='B0' else RAW)/f'full_{method}.jsonl'
        ex=prior.EX if method=='B0' else EX
        rc=core.read_json(ex/f'{method}_run.json')
        if core.sha(file)!=rc['query_log_SHA256']:
            raise ValueError('RHS log integrity failure')
        with file.open() as h:
            if sum(1 for _ in h)!=rc['nfev']:
                raise ValueError('RHS density count differs')
    crossings={}
    for lhs,rhs in (('B0','B3'),('B4','B0')):
        a=curves[lhs][0]-curves[rhs][0]
        crossings[lhs+'_'+rhs]=[int(i) for i in prior.SECONDS[1:][a[:-1]*a[1:]<0]]
    core.dump(EX/'scoring_verification.json',dict(matched_epochs=361,rms_independently_recomputed=True,
        rac_independently_recomputed=True,density_calibration_independently_recomputed=True,
        initial_state=initial_error('2026-06-21','same TLE',tracks['B0'][0],np.r_[p[0],v[0]]),
        terminal_B4_minus_B0_RAC_m=delta[-1].tolist(),approximate_crossing_right_sample_s=crossings,
        B0_B4_mean_output_drag_m_s2={m:float(np.mean(tracks[m+'_drag'][:,2])) for m in ('B0','B4')},
        B0_B4_mean_output_density={m:float(np.mean(tracks[m+'_drag'][:,1])) for m in ('B0','B4')},
        analysis_s=time.perf_counter()-start))
    historical_summary()
    chart(curves,scores,(hrs[valid],obs[valid],bg[valid],corr[valid]),{r['method']:r['worker_s'] for r in cost})
    print('SCORED',len(selected),flush=True)


if __name__=='__main__':
    core.configure_time_data()
    main()
