"""Independent scoring after V116 prediction artifacts are frozen."""
import argparse
import csv
import json
import re

import numpy as np

import analyze_swarm_multiday_density_orbit_v114 as scoring
from analyze_swarm_initial_efficiency_v115 import equivalence, rac_errors
from evaluation.swarm_density_comparison import compare_density
from run_swarm_nonadjacent_validation_v116 import (
    DAYS, EX, RAW, RES, ROOT, PERF_EX, PERF_RAW, choose_workspace, core, v112, v113, v114, v115,
)


def shell_seconds(path):
    lines = re.findall(r'^real\s+(\d+)m(\d+\.\d+)s$', path.read_text(), re.MULTILINE)
    if len(lines) != 1:
        raise ValueError(f'Missing process measurement: {path.name}')
    minutes, seconds = lines[0]
    return 60*int(minutes)+float(seconds)


def check_journal(path, expected):
    with path.open() as stream:
        densities = [json.loads(line)['density_kg_m3'] for line in stream]
    if len(densities) != expected or not np.isfinite(densities).all() or not all(x > 0 for x in densities):
        raise ValueError('Incomplete or invalid online density journal')


def baseline_density(w, cfg, receipt):
    """Score the unadjusted atmosphere only when the historical B4 fit is blocked."""
    history = core.read_json(w.ex/'dns_history_audit.json')
    if core.sha(w.cdf) != history['product']['cdf_sha256']:
        raise ValueError('Frozen DNSAPOD source changed')
    utc, obs, pred, quality, _, access = v114.pairs(w, cfg, history=False)
    core.dump(w.ex/'holdout_access.json', dict(access, B0_trajectory_sha256=receipt['trajectory_SHA256'],
                                               corrected_status='BLOCKED'))
    elapsed = (utc-v113.explicit_utc(cfg['window']['t0']))/np.timedelta64(1, 's')
    rows = []
    for h in (1, 3, 6):
        within = elapsed <= h*3600
        mask = within & quality & np.isfinite(pred) & (pred > 0)
        n = int(within.sum())
        score = compare_density(pred[mask], obs[mask])
        p95 = float(np.percentile(abs(pred[mask]-obs[mask]), 95)) if mask.any() else None
        rows.append(dict(day=w.day, hours=h, method='MSIS', **score, P95_absolute=p95,
                         nominal=n, coverage=float(mask.sum()/n), RMSE_gain_pct=None))
    core.table(w.result/'density_metrics.csv', rows)
    return rows


def science():
    choose_workspace()
    scoring.DAYS, scoring.EX, scoring.RES = DAYS, EX, RES
    core.configure_time_data()
    data = {}
    process_rows = []
    for day in DAYS:
        w = v114.Window(day)
        gate = core.read_json(w.ex/'admission.json')
        for method in v114.METHODS:
            if gate[method] != 'ADMITTED':
                continue
            receipt = core.read_json(w.ex/f'{method}_run.json')
            if method != 'B3':
                check_journal(w.raw/f'full_{method}.jsonl', receipt['nfev'])
            rotation = receipt.get('earth_rotation')
            process_rows.append(dict(day=day, method=method, method_s=shell_seconds(w.raw/f'{method}_process.log'),
                                     integration_s=receipt['integration_s'], rhs=receipt['nfev'],
                                     peak_RSS_MiB=receipt['peak_RSS_MiB'],
                                     gravity_transform_calls=rotation['count'] if rotation else None,
                                     gravity_transform_s=rotation['count']*rotation['mean_s'] if rotation else None,
                                     drag_transform_calls=receipt['nfev'] if rotation else None,
                                     drag_non_rhs_transform_calls=receipt['output_density_queries']+1 if rotation else None,
                                     drag_transform_s=None))
        rows = scoring.assess_window(w, allow_partial=False)
        if rows[0] and gate['B4'] != 'ADMITTED':
            density = baseline_density(w, rows[-1], core.read_json(w.ex/'B0_run.json'))
            rows = (*rows[:3], density, None, rows[-1])
        data[day] = rows
    fresh = scoring.summary(data)
    with (ROOT/'results/swarm_multiday_density_orbit_v114/cross_date_summary.csv').open() as stream:
        inherited = [{k: (v if k in ('day', 'cohort') else float(v) if v else None) for k, v in row.items()}
                     for row in csv.DictReader(stream)]
    if fresh:
        core.table(RES/'cross_date_summary.csv', inherited+fresh)
        core.dump(EX/'cohort_statistics.json', scoring.cohort_stats(inherited+fresh))
        scoring.chart(data, inherited+fresh)
        core.table(RES/'scientific_resources.csv', process_rows)


def performance():
    root = RES/'frame_cache'
    proto_path = PERF_EX/'protocol.json'
    proto = core.read_json(proto_path)
    tracks, receipts, resources = {}, {}, []
    for method in proto['order']:
        marker = core.read_json(PERF_EX/f'full_{method}_once.json')
        receipt = core.read_json(PERF_EX/f'full_{method}.json')
        path = PERF_RAW/f'full_{method}.npz'
        journal = path.with_suffix('.jsonl')
        if (marker['protocol_sha256'] != core.sha(proto_path) or receipt['trajectory_SHA256'] != core.sha(path)
                or receipt['query_log_SHA256'] != core.sha(journal)):
            raise ValueError('Changed benchmark artifact')
        check_journal(journal, receipt['nfev'])
        with np.load(path, allow_pickle=False) as saved:
            np.testing.assert_array_equal(saved['seconds'], v112.SECONDS)
            if (v112.digest(saved['states'][0]) != proto['initial_sha256'] or
                    not np.isfinite(saved['drag']).all() or not (saved['drag'][:, 1] > 0).all()):
                raise ValueError('Benchmark input or in-orbit density mismatch')
            tracks[method] = saved['states']
        receipts[method] = receipt
        drag, gravity, shared = (receipt[k] for k in ('drag_path', 'gravity_path', 'shared_transform'))
        n = receipt['nfev']
        if not n == drag['calls'] == gravity['calls'] == receipt['repeats']:
            raise ValueError('Incorrect counted frame path calls')
        if shared and (shared['transform_calls'], shared['cache_hits'], shared['total_calls']) != (n, n, 2*n):
            raise ValueError('Missing exact cache reuse')
        resources.append(dict(method=method, core_s=receipt['core_s'],
                              method_s=shell_seconds(PERF_RAW/f'{method}_process.log'),
                              worker_s=receipt['worker_s'], setup_s=receipt['setup_s'], rhs=n,
                              accepted_steps=receipt['accepted_steps'], peak_RSS_MiB=receipt['peak_RSS_MiB'],
                              logical_transform_calls=2*n, full_transform_calls=shared['transform_calls'] if shared else 2*n,
                              exact_duplicate_fraction=receipt['repeats']/(2*n), cache_hits=shared['cache_hits'] if shared else 0,
                              full_transform_s=shared['transform_time_s'] if shared else gravity['total_s']+drag['total_s'],
                              gravity_frame_s=gravity['total_s'], gravity_frame_mean_s=gravity['mean_s'],
                              gravity_frame_p95_s=gravity['p95_s'], drag_frame_s=drag['total_s'],
                              drag_frame_mean_s=drag['mean_s'], drag_frame_p95_s=drag['p95_s'],
                              gravity_kernel_s=receipt['gravity_kernel']['mean_s']*n,
                              density_rhs_s=receipt['density_rhs']['total_s']))
    a, b = resources
    p, q = (tracks[m] for m in proto['order'])
    position_speed, checks = equivalence(p, q, proto['limits'])
    history = core.read_json(v115.EX/'full_P0.json')
    historical_equal = (
        receipts['P0']['trajectory_SHA256'] == proto['historical_sha256'] == history['trajectory_SHA256']
        and receipts['P0']['query_log_SHA256'] == history['query_log_SHA256']
    )
    ratio = a['method_s']/b['method_s']
    gain = 100*(1-1/ratio)
    eligible = all(checks.values()) and gain >= proto['target_pct'] and historical_equal
    d = q-p
    rac = rac_errors(d[:, :3], p[:, :3], p[:, 3:])
    core.dump(PERF_EX/'acceptance.json', dict(
        metrics=position_speed, thresholds_pass=checks, historical_P0_checksums_match=historical_equal,
        P0_P2_trajectory_SHA_equal=receipts['P0']['trajectory_SHA256']==receipts['P2']['trajectory_SHA256'],
        P0_P2_journal_SHA_equal=receipts['P0']['query_log_SHA256']==receipts['P2']['query_log_SHA256'],
        RAC_delta_RMS_m=np.sqrt(np.mean(rac**2, axis=0)).tolist(),
        core_speedup=a['core_s']/b['core_s'], method_speedup=ratio, method_reduction_pct=gain,
        numerical_status='NUMERICAL_EQUIVALENCE_PASS' if all(checks.values()) else 'NUMERICAL_EQUIVALENCE_FAIL',
        performance_status='PERFORMANCE_TARGET_PASS' if gain >= proto['target_pct'] else 'PERFORMANCE_TARGET_NOT_MET',
        default_candidate_for_next_window=eligible))
    core.table(root/'resources.csv', resources)
    pos = np.linalg.norm(d[:, :3], axis=1)
    vel = np.linalg.norm(d[:, 3:], axis=1)
    core.table(root/'numerical_difference.csv', [dict(seconds=int(t), position_m=pos[i], velocity_m_s=vel[i],
                 R_m=rac[i, 0], A_m=rac[i, 1], C_m=rac[i, 2]) for i, t in enumerate(v112.SECONDS)])
    plt = scoring.plt
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.5))
    for ax, key, unit in zip(axes, ('method_s', 'full_transform_calls'), ('Whole process (s)', 'Full RHS transformations')):
        ax.bar(['P0', 'P2'], [a[key], b[key]], color=['#315d9b', '#168365'])
        ax.set_ylabel(unit)
    fig.tight_layout()
    fig.savefig(root/'performance.png', dpi=140)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope', choices=('science', 'performance'))
    if parser.parse_args().scope == 'science':
        science()
    else:
        performance()
