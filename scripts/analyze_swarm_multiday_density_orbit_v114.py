"""Post-propagation scoring and descriptive cross-window summaries."""
import argparse
import csv
from datetime import datetime
import statistics
import time

from astropy.time import Time, TimeDelta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from analyze_swarm_initial_state_comparison_v106 import initial_error
from evaluation.orbit_metrics import rac_errors
from evaluation.swarm_density_comparison import compare_density
from run_swarm_multiday_density_orbit_v114 import DAYS,EX,METHODS,RES,ROOT,Window,calibration_for,core,frozen_config,pairs,v112,v113


def reduction(baseline,candidate):
    return 100*(baseline-candidate)/baseline if baseline else None


def validated_track(w,method,cfg):
    path=w.raw/f'full_{method}.npz'
    receipt=core.read_json(w.ex/f'{method}_run.json')
    if (receipt['day']!=w.day or receipt['method']!=method
            or receipt['config_sha256']!=core.sha(w.ex/'config.json')
            or receipt['trajectory_SHA256']!=core.sha(path)):
        raise ValueError('Trajectory identity mismatch')
    if method=='B4' and receipt['calibration_sha256']!=core.sha(w.ex/'calibration.json'):
        raise ValueError('B4 calibration identity mismatch')
    if method!='B3':
        journal=w.raw/f'full_{method}.jsonl'
        if core.sha(journal)!=receipt['query_log_SHA256']:
            raise ValueError('RHS query journal integrity failure')
        with journal.open() as stream:
            if sum(1 for _ in stream)!=receipt['nfev']:
                raise ValueError('Incorrect RHS log record count')
    with np.load(path,allow_pickle=False) as archive:
        np.testing.assert_array_equal(archive['seconds'],v112.SECONDS)
        state=archive['states']
    if state.shape!=(361,6) or not np.isfinite(state).all():
        raise ValueError('Invalid trajectory grid or state')
    np.testing.assert_allclose(state[0],cfg['GCRS_si'],rtol=0,atol=1e-8)
    return state,receipt


def assess_density(w,cfg,receipt):
    cal=calibration_for(w,cfg)
    if core.sha(w.cdf)!=cal['product']['cdf_sha256']:
        raise ValueError('DNSAPOD SHA differs from frozen identity')
    with np.load(w.raw/'calibration_samples.npz',allow_pickle=False) as samples:
        mask=samples['paired']
        reconstructed=np.exp(.5*np.median(np.log(samples['observed'][mask]/samples['background'][mask])))
        np.testing.assert_allclose(reconstructed,cal['multiplier'],rtol=1e-14)
    utc,obs,pred,quality,_,access=pairs(w,cfg,history=False)
    core.dump(w.ex/'holdout_access.json',dict(access,calibration_sha256=core.sha(w.ex/'calibration.json'),
        B4_trajectory_sha256=receipt['trajectory_SHA256']))
    elapsed=(utc-v113.explicit_utc(cfg['window']['t0']))/np.timedelta64(1,'s')
    valid=quality & np.isfinite(pred) & (pred>0)
    corrected=pred*cal['multiplier']
    density=[]
    for hours in (1,3,6):
        admitted=elapsed<=hours*3600
        mask=admitted&valid
        nominal=int(admitted.sum())
        base=compare_density(pred[mask],obs[mask])
        adj=compare_density(corrected[mask],obs[mask])
        gain=reduction(base['RMSE'],adj['RMSE']) if mask.any() else None
        for method,row in [('MSIS',base),('corrected',adj)]:
            density.append(dict(day=w.day,hours=hours,method=method,**row,
                P95_absolute=float(np.percentile(np.abs((pred if method=='MSIS' else corrected)[mask]-obs[mask]),95)) if mask.any() else None,
                nominal=nominal,coverage=float(mask.sum()/nominal),RMSE_gain_pct=gain if method=='corrected' else 0.))
    core.table(w.result/'density_metrics.csv',density)
    if valid.any():
        core.table(w.result/'density_pairs.csv',[dict(utc=str(utc[i]),seconds=float(elapsed[i]),observed=obs[i],
            MSIS=pred[i],corrected=corrected[i]) for i in np.flatnonzero(valid)])
    return density,cal


def assess_window(w,allow_partial):
    started=time.perf_counter()
    gate=core.read_json(w.ex/'admission.json')
    completed=[m for m in METHODS if (w.ex/f'{m}_run.json').is_file()]
    if not allow_partial and any(gate[m]=='ADMITTED' and m not in completed for m in METHODS):
        raise ValueError('Admitted methods have not all completed')
    if not completed:
        return [],[],[],[],None,None
    cfg=frozen_config(w)
    # Validate all completed paths before future density or SP3 state decoding.
    tracks={m:validated_track(w,m,cfg) for m in completed}
    density,cal=assess_density(w,cfg,tracks['B4'][1]) if 'B4' in tracks else ([],None)
    ref_path=ROOT/cfg['reference']
    for path in (ref_path,ref_path.with_suffix('.HDR')):
        if core.sha(path)!=cfg['assets'][str(path.relative_to(ROOT))]:
            raise ValueError('Reference SHA differs from frozen input')
    epoch=Time(datetime.fromisoformat(cfg['window']['t0']))
    expected=epoch+TimeDelta(v112.SECONDS,format='sec')
    reference=core.load_sp3_reference([ref_path]).take_exact(expected)
    p,v=core.transform_state(reference.positions_m,reference.velocities_m_s,reference.times,'ITRS','GCRS')
    initial=initial_error(w.day,'same TLE',np.asarray(cfg['GCRS_si']),np.r_[p[0],v[0]])
    initial['TLE_age_hours']=cfg['TLE']['age_hours']
    metrics_rows,points,costs,comparisons=[],[],[],[]
    for m,(state,receipt) in tracks.items():
        e,s,rac=residuals(state,p,v)
        np.testing.assert_allclose(rac,rac_errors(state[:,:3]-p,p,v),rtol=0,atol=1e-9)
        rows=metrics(w.day,m,'SGP4' if m=='B3' else 'RK45',v112.SECONDS,e,s,rac)
        for r in rows:
            n=r['n']
            np.testing.assert_allclose(r['RMS_m'],np.sqrt(np.sum((state[:n,:3]-p[:n])**2)/n),rtol=1e-14)
            r.update(terminal_signed_A_m=float(rac[n-1,1]),initial_position_m=float(e[0]),initial_velocity_m_s=float(s[0]))
        metrics_rows.extend(rows)
        points.extend(dict(day=w.day,method=m,seconds=int(sec),position_error_m=e[i],velocity_error_m_s=s[i],
                           R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2]) for i,sec in enumerate(v112.SECONDS))
        costs.append(dict(day=w.day,method=m,compute_s=receipt['integration_s'],
            compute_scope='SGP4 kernel' if m=='B3' else 'RK45 including in-RHS journal writes',
            core_plus_output_s=receipt['wall_s'],worker_wall_s=receipt['worker_wall_s'],
            post_compute_and_outputs_s=receipt['post_propagation_s'],method_preparation_s=receipt['method_preparation_s'],
            shared_prepare_s=cfg['preparation_s'],initial_conversion_s=cfg['initial_conversion_s'],
            calibration_preparation_s=cal['calibration_wall_s'] if m=='B4' else None,
            coefficient_s=cal['coefficient_s'] if m=='B4' else None,
            density_read_coordinates_s=core.read_json(w.ex/'calibration_access.json')['read_coordinates_s'] if m=='B4' else None,
            density_read_and_query_s=core.read_json(w.ex/'calibration_access.json')['read_and_query_s'] if m=='B4' else None,
            accepted_steps=receipt.get('accepted_steps'),RHS=receipt['nfev'],
            density_rhs_queries=receipt['successful_rhs_density_queries'],output_density_queries=receipt['output_density_queries'],
            peak_RSS_MiB=receipt['peak_RSS_MiB']))
    lookup={(r['method'],r['hours']):r for r in metrics_rows}
    for new,base in [('B0','B3'),('B4','B0'),('B4','B3')]:
        if new not in tracks or base not in tracks:
            continue
        for hours in (1,3,6):
            a,b=lookup[base,hours],lookup[new,hours]
            comparisons.append(dict(day=w.day,method=new,baseline=base,hours=hours,
              rms_reduction_m=a['RMS_m']-b['RMS_m'],rms_gain_pct=reduction(a['RMS_m'],b['RMS_m']),
              terminal_reduction_m=a['terminal_m']-b['terminal_m'],terminal_gain_pct=reduction(a['terminal_m'],b['terminal_m']),
              along_RMS_reduction_m=a['A_RMS_m']-b['A_RMS_m'],along_RMS_gain_pct=reduction(a['A_RMS_m'],b['A_RMS_m'])))
    increments=None
    if 'B0' in tracks and 'B4' in tracks:
        diff=tracks['B4'][0][:,:3]-tracks['B0'][0][:,:3]
        increments=dict(B4_minus_B0_terminal_RAC_m=rac_errors(diff,p,v)[-1].tolist(),
                        B4_minus_B0_terminal_position_distance_m=float(np.linalg.norm(diff[-1])))
    for name,rows in [('orbit_metrics',metrics_rows),('orbit_and_rac',points),('costs',costs),('comparisons',comparisons),
                      ('initial_diagnostics',[initial])]:
        if rows:
            core.table(w.result/(name+'.csv'),rows)
    core.dump(w.ex/'verification.json',dict(matched_epochs=len(expected),scored_methods=completed,
              independent_RMS_and_RAC=True,initial_state=initial,trajectory_increment=increments,
              scoring_wall_s=time.perf_counter()-started))
    return metrics_rows,points,costs,density,cal,cfg


def load_old():
    old='20260621'
    dens=ROOT/'results/swarm_density_initial_increment_v113'
    exp=ROOT/'experiments/swarm_density_initial_increment_v113'
    def read(name):
        with (dens/name).open() as f:
            return list(csv.DictReader(f))
    metrics_rows=[dict(method=r['method'],hours=int(r['hours']),RMS_m=float(r['RMS_m']),
                       terminal_m=float(r['terminal_m']),A_RMS_m=float(r['A_RMS_m'])) for r in read('orbit_metrics.csv')]
    density=[dict(method=r['method'],hours=6,RMSE=float(r['RMSE']),coverage=float(r['coverage'])) for r in read('density_metrics.csv')]
    costs=[dict(day=old,method=r['method'],worker_wall_s=float(r['worker_s'])) for r in read('resources.csv')]
    return metrics_rows,[],costs,density,core.read_json(exp/'calibration_freeze.json'),dict(TLE=dict(
        age_hours=(Time('2026-06-21T04:33:02')-Time(core.read_json(v112.EX/'experiment_config.json')['TLE']['epoch'])).sec/3600))


def summary(data):
    rows=[]
    for day,(ms,_,_,density,cal,cfg) in data.items():
        if not ms:
            continue
        entry=dict(day=day,cohort='exposed development' if day=='20260621' else 'preregistered repetition',
            TLE_age_hours=cfg['TLE']['age_hours'],multiplier=cal['multiplier'] if cal else None)
        for name,method in [('unadjusted_density','MSIS'),('adjusted_density','corrected')]:
            q=next((r for r in density if r['hours']==6 and r['method']==method),{})
            entry[name+'_RMSE']=q.get('RMSE')
            entry[name+'_coverage']=q.get('coverage')
        for m in METHODS:
            row=next((r for r in ms if r['hours']==6 and r['method']==m),{})
            for col in ('RMS_m','terminal_m','A_RMS_m'):
                entry[m+'_'+col]=row.get(col)
        for key,new,base in [('B0_vs_B3_RMS','B0_RMS_m','B3_RMS_m'),('B0_vs_B3_terminal','B0_terminal_m','B3_terminal_m'),
                             ('B4_vs_B0_RMS','B4_RMS_m','B0_RMS_m'),('B4_vs_B0_terminal','B4_terminal_m','B0_terminal_m'),
                             ('B4_vs_B3_RMS','B4_RMS_m','B3_RMS_m'),('B4_vs_B3_terminal','B4_terminal_m','B3_terminal_m'),
                             ('B4_vs_B0_along','B4_A_RMS_m','B0_A_RMS_m'),('density','adjusted_density_RMSE','unadjusted_density_RMSE')]:
            x,y=entry[base],entry[new]
            entry[key+'_gain_pct']=reduction(x,y) if x is not None and y is not None else None
            entry[key+'_reduction']=x-y if x is not None and y is not None else None
        rows.append(entry)
    return rows


def cohort_stats(rows):
    keys=('B0_vs_B3_RMS','B0_vs_B3_terminal','B4_vs_B3_RMS','B4_vs_B3_terminal',
          'density','B4_vs_B0_RMS','B4_vs_B0_terminal')
    result={}
    for name,selection in [('new',[r for r in rows if r['day'] in DAYS]),('all',rows)]:
        stats={}
        for key in keys:
            eligible=[(r[key+'_gain_pct'],r['day']) for r in selection if r[key+'_gain_pct'] is not None]
            if eligible:
                stats[key]=dict(available=len(eligible),improved=sum(v>0 for v,_ in eligible),
                    median_gain_pct=statistics.median(v for v,_ in eligible),best=max(eligible),worst=min(eligible))
        paired=[r for r in selection if all(r[key+'_gain_pct'] is not None for key in keys[-3:])]
        stats['density_RMS_and_terminal_joint']=dict(available=len(paired),
            improved=sum(all(r[key+'_gain_pct']>0 for key in keys[-3:]) for r in paired))
        result[name]=stats
    return result


def chart(data,rows):
    def save(fig,name):
        fig.tight_layout()
        fig.savefig(RES/(name+'.png'),dpi=125)
        plt.close(fig)
    colors=dict(B0='#315d9b',B3='#916638',B4='#168365')
    fresh=[day for day in DAYS if day in data and data[day][1]]
    if fresh:
        for field,label,filename in [('position_error_m','3D position error (m)','position_error'),
                                       ('A_m','Signed along-track error (m)','along_error')]:
            fig,axes=plt.subplots(len(fresh),1,figsize=(8,2.9*len(fresh)),sharex=True,squeeze=False)
            for ax,day in zip(axes[:,0],fresh):
                for m in METHODS:
                    seq=[r for r in data[day][1] if r['method']==m]
                    if seq:
                        ax.plot([r['seconds']/3600 for r in seq],[r[field] for r in seq],label=m,color=colors[m])
                ax.set(title=day,ylabel=label);ax.legend()
            axes[-1,0].set_xlabel('Hours after origin')
            save(fig,filename)
    for field,label,name in [('RMS_m','Six-hour cumulative RMS (m)','cumulative_rms'),
                             ('terminal_m','Six-hour terminal error (m)','terminal_error')]:
        fig,ax=plt.subplots(figsize=(8,3.7))
        for j,m in enumerate(METHODS):
            for i,r in enumerate(rows):
                val=r[m+'_'+field]
                if val is not None:
                    ax.bar(i+(j-1)*.24,val,width=.22,color=colors[m],label=m if i==0 else None)
        ax.set(xticks=range(len(rows)),xticklabels=[r['day'] for r in rows],ylabel=label)
        ax.legend();save(fig,name)
    paired=[r for r in rows if r['density_gain_pct'] is not None and r['B4_vs_B0_RMS_gain_pct'] is not None]
    if paired:
        fig,ax=plt.subplots(figsize=(8,3.7))
        for i,r in enumerate(paired):
            ax.bar(i-.12,r['unadjusted_density_RMSE']*1e12,width=.23,label='MSIS' if i==0 else None,color=colors['B0'])
            ax.bar(i+.12,r['adjusted_density_RMSE']*1e12,width=.23,label='Adjusted' if i==0 else None,color=colors['B4'])
        ax.set(xticks=range(len(paired)),xticklabels=[r['day'] for r in paired],ylabel='Density RMSE (10⁻¹² kg/m³)')
        ax.legend();save(fig,'density_rmse')
        fig,ax=plt.subplots(figsize=(7.5,4))
        for r in paired:
            x,y=r['density_gain_pct'],r['B4_vs_B0_RMS_gain_pct']
            ax.scatter(x,y,color=colors['B4']);ax.annotate(r['day'],(x,y),xytext=(4,4),textcoords='offset points')
        ax.axhline(0,color='grey',lw=.6);ax.axvline(0,color='grey',lw=.6)
        ax.set(xlabel='Density RMSE improvement (%)',ylabel='Orbit cumulative RMS improvement (%)')
        save(fig,'density_vs_orbit')
    if fresh:
        fig,ax=plt.subplots(figsize=(7.5,4))
        for day in fresh:
            row=next(r for r in rows if r['day']==day)
            for c in data[day][2]:
                m=c['method'];x,y=c['worker_wall_s'],row[m+'_RMS_m']
                ax.scatter(x,y,color=colors[m]);ax.annotate(day[-2:]+' '+m,(x,y),xytext=(4,4),textcoords='offset points')
        ax.set(xscale='log',xlabel='Complete method process (s, log scale)',ylabel='Six-hour RMS (m)')
        save(fig,'accuracy_cost')


def main(allow_partial=False):
    core.configure_time_data()
    data={'20260621':load_old()}
    for day in DAYS:
        data[day]=assess_window(Window(day),allow_partial)
    rows=summary(data)
    core.table(RES/'cross_date_summary.csv',rows)
    core.dump(EX/'cohort_statistics.json',cohort_stats(rows))
    chart(data,rows)
    print('Scored cohorts:',[r['day'] for r in rows],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-partial',action='store_true',help='Score completed tracks only after all authorized execution stops')
    main(parser.parse_args().allow_partial)
