"""Score completed V100 tracks and verify all actual density-query records."""
import json
import math
import time

from astropy.time import Time, TimeDelta
import numpy as np

from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from analyze_swarm_density_orbit_replay_v96 import metrics
import run_swarm_3d_density_orbit_v100 as run

prior = run.prior


def audit_queries(method, receipt):
    log = run.RAW/f'full_{method}.jsonl'
    run.v98.v96.verify(log, receipt['query_log_SHA256'])
    rhs = tie = 0
    ranges, margins, msis_probes = [], [], []
    with log.open() as handle:
        for line in handle:
            row = json.loads(line)
            if row['event']=='RHS_drag':
                if row['density_kg_m3']<=0 or not np.isfinite(row['density_kg_m3']):
                    raise ValueError('Invalid RHS density')
                if method == 'B' and rhs % 40 == 0:
                    msis_probes.append(row)
                rhs += 1
            elif row['event']=='TIEGCM_density':
                if not row['valid'] or not np.isfinite(row['rho_kg_m3']) or row['rho_kg_m3']<=0:
                    raise ValueError('Invalid accepted density query')
                frames = [row['recent']]
                if 'previous' in row:
                    frames.append(row['previous'])
                for frame in frames:
                    if len(frame['corners'])!=4 or len(frame['vertical_brackets'])!=4:
                        raise ValueError('Missing spatial interpolation receipt')
                    if Time(frame['snapshot'],scale='utc') >= Time(run.T0,scale='utc'):
                        raise ValueError('Future snapshot use')
                    margins.append(frame['top_margin_m'])
                tie += 1
                ranges.append(row['rho_kg_m3'])
    if rhs!=receipt['nfev'] or rhs!=receipt['successful_rhs_density_queries']:
        raise ValueError('RHS count mismatch')
    if method in 'CDEF' and tie!=rhs+len(run.OUTPUT):
        raise ValueError('Snapshot query count mismatch')
    audit = dict(rhs=rhs,snapshot_queries=tie,min_rho=min(ranges,default=None),
                 max_rho=max(ranges,default=None),min_top_margin_m=min(margins,default=None))
    if msis_probes:
        from atmosphere.density_interface import DensityQuery
        from atmosphere.msis_density_provider import MsisDrivers
        epoch = Time(run.T0,scale='utc')
        driver = MsisDrivers(**prior.read_json(run.EX/'initial.json')['driver'])
        provider = prior.Msise00Provider(run.ConstantDrivers(driver))
        costs = []
        for sample in msis_probes:
            query = DensityQuery.from_itrs(epoch + TimeDelta(sample['seconds'],format='sec'),
                                          sample['position_itrs_m'])
            start = time.perf_counter()
            density = provider.density_kg_m3(query)
            costs.append(time.perf_counter()-start)
            np.testing.assert_allclose(density,sample['density_kg_m3'],rtol=1e-6,atol=0)
        audit['isolated_frozen_msis_benchmark'] = dict(n=len(costs),mean_s=float(np.mean(costs)),
                                                      p95_s=float(np.percentile(costs,95)))
    return audit


def analyze():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    started = prior.read_json(run.EX/'initial.json')
    epoch = Time(started['t0_utc'],scale='utc')
    ref = run.reference(epoch)
    if [src['sha256'] for src in ref.metadata['sources']] != [src['sha256'] for src in started['references']]:
        raise ValueError('SP3 files changed since initialization')
    p,v = prior.transform_state(ref.positions_m[::6],ref.velocities_m_s[::6],ref.times[::6],'ITRS','GCRS')
    rows, resources, curves, differences, statuses = [], [], [], [], []
    audits, tracks = {}, {}
    fig, axes = plt.subplots(2,2,figsize=(10,6),sharex=True)
    for method in 'ABCDEF':
        path = run.RAW/f'full_{method}.npz'
        receipt_path = path.with_suffix('.json')
        if method!='A' and not receipt_path.is_file():
            state = 'BLOCKED_SPATIAL' if method in 'CDEF' and prior.read_json(run.EX/f'{method}_coverage.json')['reasons'] else 'FAILED_OR_INCOMPLETE'
            statuses.append(dict(method=method,status=state))
            continue
        receipt = prior.read_json(receipt_path) if method!='A' else None
        run.v98.v96.verify(path, receipt['trajectory_SHA256'] if receipt else started['A_track_sha256'])
        with np.load(path,allow_pickle=False) as data:
            np.testing.assert_array_equal(data['seconds'],run.OUTPUT)
            states = data['states']
        np.testing.assert_array_equal(states[0],started['initial'])
        if run.v98.digest(states[0])!=started['initial_sha256'] or states.shape!=(361,6) or not np.isfinite(states).all():
            raise ValueError('Invalid trajectory state')
        tracks[method] = states
        error,speed,rac = residuals(states,p,v)
        for row in metrics('2023-03-22',method,'SGP4' if method=='A' else 'RK45',run.OUTPUT,error,speed,rac):
            n = row['n']
            row['terminal_velocity_m_s'] = float(speed[n-1])
            for field, data in zip(('RMS_m','velocity_RMS_m_s','R_RMS_m','A_RMS_m','C_RMS_m'),
                                   (error,speed,*rac.T)):
                independent = math.sqrt(math.fsum(float(sample)**2 for sample in data[:n])/n)
                np.testing.assert_allclose(row[field],independent,rtol=1e-14)
            rows.append(row)
        statuses.append(dict(method=method,status='COMPLETE_CONDITIONAL'))
        audit = audit_queries(method,receipt) if receipt else dict(rhs=0,snapshot_queries=0)
        audits[method] = dict(audit, trajectory_sha256=prior.sha(path), RMS_scalar_check=True)
        perf = prior.read_json(run.EX/f'{method}_performance.json') if method in 'CDEF' else {}
        coverage = prior.read_json(run.EX/f'{method}_coverage.json') if method in 'CDEF' else {}
        resources.append(dict(method=method, propagation_wall_s=receipt['wall_s'] if receipt else started['A_wall_s'],
            query_mean_s=perf.get('query_mean_s',audit.get('isolated_frozen_msis_benchmark',{}).get('mean_s')),
            query_p95_s=perf.get('query_p95_s',audit.get('isolated_frozen_msis_benchmark',{}).get('p95_s')),
            query_timing_kind='isolated replay' if method=='B' else ('live' if perf else None),
            snapshot_prepare_wall_s=coverage.get('snapshot_prepare_wall_s'),end_to_end_wall_s=perf.get('end_to_end_wall_s'),
            peak_process_RSS_MiB=receipt['peak_RSS_MiB'] if receipt else started.get('A_peak_RSS_MiB'),
            rhs=audit['rhs'],density_queries=audit['rhs']+len(run.OUTPUT) if receipt else 0))
        for i,seconds in enumerate(run.OUTPUT):
            curves.append(dict(method=method,seconds=int(seconds),position_m=error[i],
                               R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2],velocity_m_s=speed[i]))
        for ax,series,label in zip(axes.flat,(error,*rac.T),('3D','Radial','Along-track','Cross-track')):
            ax.plot(run.OUTPUT/3600,series,label=method)
            ax.set(xlabel='Hours from t0',ylabel=f'{label} (m)')
            ax.grid(alpha=.25)
    for candidate,baseline in [('C','B'),('C','A'),('D','C'),('E','C'),('F','C')]:
        if candidate not in tracks or baseline not in tracks:
            continue
        delta = np.linalg.norm(tracks[candidate][:,:3]-tracks[baseline][:,:3],axis=1)
        first = next(r for r in rows if r['method']==baseline and r['hours']==6)
        second = next(r for r in rows if r['method']==candidate and r['hours']==6)
        differences.append(dict(comparison=f'{candidate}-{baseline}',terminal_trajectory_separation_m=delta[-1],
            trajectory_separation_RMS_m=float(np.sqrt(np.mean(delta**2))),
            SP3_RMS_delta_m=second['RMS_m']-first['RMS_m']))
    axes[0,0].legend(ncol=3)
    fig.suptitle('2023-03-22 Swarm-A | V100 conditional SP3 residuals')
    fig.tight_layout()
    with (run.RES/'trajectory_RAC.png').open('xb') as handle:
        fig.savefig(handle,dpi=150)
    plt.close(fig)
    prior.table(run.RES/'orbit_horizon_metrics.csv',rows)
    prior.table(run.RES/'orbit_timeseries.csv',curves)
    prior.table(run.RES/'resource_usage.csv',resources)
    prior.table(run.RES/'method_status.csv',statuses)
    if differences:
        prior.table(run.RES/'sensitivity.csv',differences)
    prior.dump(run.EX/'verification.json',audits)


if __name__=='__main__':
    prior.configure_time_data()
    analyze()
