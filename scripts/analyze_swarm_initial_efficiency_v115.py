"""Independent post-freeze numerical equivalence and SP3 scoring."""
from datetime import datetime
import csv
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from astropy.time import Time, TimeDelta

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from evaluation.orbit_metrics import rac_errors
from run_swarm_initial_efficiency_v115 import EX,RAW,RES,WINDOW,ORDER,LIMITS,ROOT,core,v112,frozen_config


def equivalence(p,q,limits):
    if p.shape!=(361,6) or p.shape!=q.shape or not (np.isfinite(p).all() and np.isfinite(q).all()):
        raise ValueError('Require complete finite native output states')
    delta=q-p
    pos=np.linalg.norm(delta[:,:3],axis=1)
    vel=np.linalg.norm(delta[:,3:],axis=1)
    scores=dict(position_RMS_m=float(np.sqrt(np.mean(pos**2))),max_position_m=float(pos.max()),
                terminal_position_m=float(pos[-1]),velocity_RMS_m_s=float(np.sqrt(np.mean(vel**2))),
                max_velocity_m_s=float(vel.max()))
    return scores,{key:scores[key]<=value for key,value in limits.items()}


def main():
    protocol=core.read_json(EX/'protocol.json')
    cfg=frozen_config(WINDOW)
    if protocol['config_sha256']!=core.sha(WINDOW.ex/'config.json') or protocol['limits']!=LIMITS:
        raise ValueError('Scoring config changed')
    receipts,states={},{}
    for m in ORDER:
        marker=core.read_json(EX/f'full_{m}_once.json')
        if marker['protocol_sha256']!=core.sha(EX/'protocol.json'):
            raise ValueError('Run protocol checksum changed')
        r=core.read_json(EX/f'full_{m}.json')
        path=RAW/f'full_{m}.npz'
        if (core.sha(path)!=r['trajectory_SHA256'] or core.sha(RAW/f'full_{m}.jsonl')!=r['query_log_SHA256']
                or not r['positive_output_density'] or not r['valid_states']):
            raise ValueError('Run identity or sanity check failed')
        with (RAW/f'full_{m}.jsonl').open() as journal:
            import json
            rho=[json.loads(line)['density_kg_m3'] for line in journal]
        if len(rho)!=r['nfev'] or len(rho)!=r['successful_rhs_density_queries'] or not (
            np.isfinite(rho).all() and min(rho)>0
        ):
            raise ValueError('Invalid RHS density audit')
        with np.load(path,allow_pickle=False) as z:
            np.testing.assert_array_equal(z['seconds'],v112.SECONDS)
            states[m]=z['states']
        np.testing.assert_array_equal(states[m][0],cfg['GCRS_si'])
        receipts[m]=r
    p,q=(states[m] for m in ORDER)
    numerical,checks=equivalence(p,q,protocol['limits'])
    diff=q-p
    rac=rac_errors(diff[:,:3],p[:,:3],p[:,3:])
    a,b=(receipts[m] for m in ORDER)
    logs=(RAW/'propagation.log').read_text()
    elapsed=[60*int(minutes)+float(seconds) for minutes,seconds in re.findall(r'^real\s+(\d+)m(\d+\.\d+)s$',logs,re.M)]
    if len(elapsed)!=2:
        raise ValueError('Missing both shell full process timer records')
    full_process=dict(zip(ORDER,elapsed))
    drop=100*(1-elapsed[1]/elapsed[0])
    perf=dict(core_speedup=a['core_s']/b['core_s'],method_speedup=elapsed[0]/elapsed[1],
              worker_speedup=a['worker_s']/b['worker_s'],full_process_s=full_process,
              method_reduction_pct=drop,RHS_reduction_pct=100*(1-b['nfev']/a['nfev']))
    with np.load(WINDOW.raw/'full_B4.npz',allow_pickle=False) as saved:
        historical=saved['states']
    if core.sha(WINDOW.raw/'full_B4.npz')!=protocol['historical_track_sha256']['B4']:
        raise ValueError('V114 baseline changed')
    core.dump(EX/'acceptance.json',dict(metrics=numerical,checks=checks,
        P0_vs_V114_max_position_m=float(np.linalg.norm(p[:,:3]-historical[:,:3],axis=1).max()),
        RAC_RMS_m=np.sqrt(np.mean(rac**2,axis=0)).tolist(),terminal_RAC_m=rac[-1].tolist(),performance=perf,
        numerical_status='NUMERICAL_EQUIVALENCE_PASS' if all(checks.values()) else 'NUMERICAL_EQUIVALENCE_FAIL',
        performance_status='PERFORMANCE_TARGET_PASS' if drop>=protocol['full_process_reduction_target_pct'] else 'PERFORMANCE_TARGET_NOT_MET'))
    core.configure_time_data()
    path=ROOT/cfg['reference']
    for asset in (path,path.with_suffix('.HDR')):
        if core.sha(asset)!=cfg['assets'][str(asset.relative_to(ROOT))]:
            raise ValueError('Reference checksum changed')
    t=Time(datetime.fromisoformat(cfg['window']['t0']))
    ref=core.load_sp3_reference([path]).take_exact(t+TimeDelta(v112.SECONDS,format='sec'))
    pr,vr=core.transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    rows=[]
    for m in ORDER:
        e,v,r=residuals(states[m],pr,vr)
        rows.extend(metrics(WINDOW.day,m,'RK45',v112.SECONDS,e,v,r))
    core.table(RES/'sp3_metrics.csv',rows)
    core.table(RES/'numerical_series.csv',[dict(seconds=int(sec),position_m=float(np.linalg.norm(diff[i,:3])),
        velocity_m_s=float(np.linalg.norm(diff[i,3:])),R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2]) for i,sec in enumerate(v112.SECONDS)])
    cost=[dict(method=m,core_s=r['core_s'],method_s=full_process[m],worker_s=r['worker_s'],prep_s=r['prep_s'],
       outputs_s=r['output_diagnostics_and_write_s'],RHS=r['nfev'],accepted_steps=r['accepted_steps'],
       rejected_steps=(r['nfev']-2)//6-r['accepted_steps'],rho_queries=r['successful_rhs_density_queries'],
       RSS_MiB=r['peak_RSS_MiB'],**{k+'_step_s':v for k,v in r['step_s'].items()}) for m,r in receipts.items()]
    core.table(RES/'resources.csv',cost)
    plt.plot(v112.SECONDS/3600,np.linalg.norm(diff[:,:3],axis=1))
    plt.xlabel('Hours');plt.ylabel('P1 minus P0 position norm (m)')
    plt.tight_layout();plt.savefig(RES/'position_difference.png',dpi=125);plt.close()
    fig,axes=plt.subplots(2,2,figsize=(8,6))
    for ax,key,label in zip(axes.flat,('core_s','method_s','RHS','median_step_s'),
                           ('Core integration (s)','Method time (s)','RHS calls','Median accepted step (s)')):
        ax.bar(ORDER,[r[key] for r in cost],color=['#315d9b','#168365']);ax.set_ylabel(label)
    fig.tight_layout();fig.savefig(RES/'performance.png',dpi=125)
    fig,ax=plt.subplots(figsize=(6,4))
    for m,r in zip(ORDER,cost):
        error=next(x['RMS_m'] for x in rows if x['hours']==6 and x['method']==m)
        ax.scatter(r['method_s'],error,label=m)
    ax.set(xlabel='Method time (s)',ylabel='Six-hour SP3 RMS (m)');ax.legend()
    fig.tight_layout();fig.savefig(RES/'precision_cost.png',dpi=125);plt.close(fig)
    history=ROOT/'results/swarm_multiday_density_orbit_v114/cross_date_summary.csv'
    with history.open() as f:
        old=list(csv.DictReader(f))
    fig,ax=plt.subplots(figsize=(6,4))
    for r in old:
        d=r['day']
        if d=='20260621':
            initial=499.517002
        else:
            path=ROOT/'results/swarm_multiday_density_orbit_v114'/d/'initial_diagnostics.csv'
            with path.open() as f:
                initial=float(next(csv.DictReader(f))['position_m'])
        y=float(r['B0_RMS_m'])
        ax.scatter(initial,y,color='#315d9b')
        ax.annotate(d,(initial,y),xytext=(5,5),textcoords='offset points')
    ax.set(xlabel='Inherited TLE initial position residual (m)',ylabel='Six-hour original RK45 RMS (m)')
    fig.tight_layout();fig.savefig(RES/'historical_initial_vs_orbit.png',dpi=125);plt.close(fig)


if __name__=='__main__':
    main()
