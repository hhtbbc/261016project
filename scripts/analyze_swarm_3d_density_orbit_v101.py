"""V101 scoring and comparison with the immutable V100 first window."""
import csv
import json
import math

from astropy.time import Time
import numpy as np

import analyze_swarm_3d_density_orbit_v100 as v100_audit
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from analyze_swarm_density_orbit_replay_v96 import metrics
import run_swarm_3d_density_orbit_v101 as run

prior = run.prior


def cross_windows(previous, current):
    data = []
    fields = ['RMS_m','terminal_m','R_RMS_m','A_RMS_m','C_RMS_m','velocity_RMS_m_s']
    for label,rows in [('V100',previous),('V101',current)]:
        by_method = {r['method']:r for r in rows if int(r['hours'])==6}
        for base in ('B','A'):
            if 'C' not in by_method or base not in by_method:
                continue
            candidate,baseline=by_method['C'],by_method[base]
            delta={name:float(candidate[name])-float(baseline[name]) for name in fields}
            data.append(dict(window=label,date=candidate['date'],comparison=f'C-{base}',
                baseline_RMS_m=float(baseline['RMS_m']),S7_RMS_m=float(candidate['RMS_m']),
                improvement_percent=-100*delta['RMS_m']/float(baseline['RMS_m']),
                **{f'delta_{name}':value for name,value in delta.items()}))
    return data


def check_snapshot_log(path, expected_queries):
    matched = 0
    with path.open() as handle:
        for line in handle:
            row=json.loads(line)
            if row['event']!='TIEGCM_density':
                continue
            native=row['recent']
            if ('previous' in row or native['file']!=run.NC.name or native['record']!=16
                    or native['snapshot']!=run.SNAPSHOT+'.000'
                    or row['coordinates']['assumption']!='A_WGS84_AS_NATIVE_ZG'):
                raise ValueError('Unexpected snapshot or coordinate mapping in RHS log')
            matched += 1
    if matched!=expected_queries:
        raise ValueError('Snapshot identity audit count does not close')
    return matched


def analyze():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    initial=prior.read_json(run.EX/'initial.json')
    epoch=Time(initial['t0_utc'],scale='utc')
    run.v98.v96.verify(run.SP3,run.EXPECTED[run.SP3])
    ref=run.reference(epoch)
    pos,vel=prior.transform_state(ref.positions_m[::6],ref.velocities_m_s[::6],ref.times[::6],'ITRS','GCRS')
    fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=True)
    rows,series,resources,statuses,verification=[],[],[],[],{}
    # The existing journal verifier uses its active module context for paths and epoch.
    v100_audit.run=run
    for method in 'ABC':
        path=run.RAW/f'full_{method}.npz'
        receipt=path.with_suffix('.json')
        if method!='A' and not receipt.is_file():
            statuses.append(dict(method=method,status='BLOCKED_OR_FAILED'))
            continue
        record=prior.read_json(receipt) if method!='A' else {}
        run.v98.v96.verify(path,record.get('trajectory_SHA256',initial['A_track_sha256']))
        with np.load(path,allow_pickle=False) as data:
            np.testing.assert_array_equal(data['seconds'],run.OUTPUT)
            states=data['states']
        np.testing.assert_array_equal(states[0],initial['initial'])
        if not np.isfinite(states).all() or states.shape!=(361,6) or run.v98.digest(states[0])!=initial['initial_sha256']:
            raise ValueError('Invalid states or shared initialization')
        error,speed,rac=residuals(states,pos,vel)
        for row in metrics('2023-03-21',method,'SGP4' if method=='A' else 'RK45',run.OUTPUT,error,speed,rac):
            n=row['n']
            row['terminal_velocity_m_s']=float(speed[n-1])
            for name,values in zip(('RMS_m','velocity_RMS_m_s','R_RMS_m','A_RMS_m','C_RMS_m'),(error,speed,*rac.T)):
                scalar=math.sqrt(math.fsum(float(x)**2 for x in values[:n])/n)
                np.testing.assert_allclose(row[name],scalar,rtol=1e-14)
            rows.append(row)
        statuses.append(dict(method=method,status='COMPLETE_CONDITIONAL'))
        performance=prior.read_json(run.EX/f'{method}_performance.json') if record else {}
        audit=v100_audit.audit_queries(method,record) if record else dict(rhs=0,snapshot_queries=0)
        if method=='C':
            audit['snapshot_identity_checks']=check_snapshot_log(path.with_suffix('.jsonl'),audit['rhs']+len(run.OUTPUT))
        benchmark=audit.get('isolated_frozen_msis_benchmark',{})
        verification[method]=dict(audit,t0_SHA256=run.v98.digest(states[0]),trajectory_SHA256=prior.sha(path),
                                  metric_scalar_check=True,exact_SP3_epochs=len(states))
        resources.append(dict(method=method,wall_s=record.get('wall_s',initial['A_wall_s']),
             end_to_end_wall_s=performance.get('end_to_end_wall_s',initial['A_wall_s']),
             snapshot_prepare_wall_s=performance.get('snapshot_prepare_wall_s'),
             query_mean_s=performance.get('query_mean_s') or benchmark.get('mean_s'),
             query_p95_s=performance.get('query_p95_s') or benchmark.get('p95_s'),
             query_timing='LIVE' if method=='C' else ('ISOLATED' if method=='B' else 'N/A'),
             RHS=audit['rhs'],density_queries=audit['rhs']+len(run.OUTPUT) if record else 0,
             peak_RSS_MiB=record.get('peak_RSS_MiB',initial['A_peak_RSS_MiB'])))
        for index,seconds in enumerate(run.OUTPUT):
            series.append(dict(method=method,seconds=int(seconds),position_m=error[index],velocity_m_s=speed[index],
                R_m=rac[index,0],A_m=rac[index,1],C_m=rac[index,2]))
        for ax,values,label in zip(axes.flat,(error,*rac.T),('3D','Radial','Along-track','Cross-track')):
            ax.plot(run.OUTPUT/3600,values,label=method)
            ax.set(xlabel='Hours since t0',ylabel=f'{label} (m)')
            ax.grid(alpha=.25)
    axes[0,0].legend()
    fig.suptitle('2023-03-21 Swarm-A | V101 conditional SP3 residuals')
    fig.tight_layout()
    with (run.RES/'trajectory_RAC.png').open('xb') as handle:
        fig.savefig(handle,dpi=150)
    plt.close(fig)
    with (run.v100.RES/'orbit_horizon_metrics.csv').open() as handle:
        cross=cross_windows(list(csv.DictReader(handle)),rows)
    for key,values in [('orbit_horizon_metrics',rows),('orbit_timeseries',series),('resources',resources),
                       ('cross_window',cross),('method_status',statuses)]:
        prior.table(run.RES/f'{key}.csv',values)
    prior.dump(run.EX/'verification.json',verification)


if __name__=='__main__':
    prior.configure_time_data()
    analyze()
