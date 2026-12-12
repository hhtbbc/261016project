"""Cross-check official platform indicators and score the sequential cache pair."""
import argparse
from collections import Counter
import csv

import cdflib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from analyze_swarm_initial_efficiency_v115 import equivalence
from orbit.two_body import EARTH_MU
from analyze_swarm_nonadjacent_validation_v116 import check_journal, shell_seconds
from run_swarm_initial_state_diagnosis_v117 import EX, RES, ROOT, SOURCE, v112, core, safe, tle_rows
import swarm_frame_benchmark_v117 as benchmark


def groups(times, mask):
    """Group active rows separated by at most 120 seconds; gaps remain counted."""
    indices = np.flatnonzero(mask)
    if not len(indices):
        return []
    active = times[indices]
    blocks = np.split(active, np.flatnonzero(np.diff(active)>np.timedelta64(120, 's'))+1)
    return [dict(first_UTC=str(block[0]), last_UTC=str(block[-1]), nonzero_rows=len(block)) for block in blocks]


def platform_evidence():
    acquisitions = core.read_json(EX/'platform_download.json')
    when = np.datetime64('2026-07-21T06:00:02', 'ns')
    data = {}
    for product, receipt in acquisitions.items():
        path = ROOT/receipt['cdf_path']
        if core.sha(path) != receipt['cdf_SHA256'] or core.sha(ROOT/receipt['path']) != receipt['zip_SHA256']:
            raise ValueError(f'{product} source changed')
        with cdflib.CDF(path) as cdf:
            attrs = cdf.globalattsget()
            if attrs['File_Version'] != ['0602'] or attrs['Mission'] != ['Swarm']:
                raise ValueError('Expected official Swarm Level 1B 0602')
            if cdf.varinq('Timestamp').Data_Type_Description != 'CDF_EPOCH':
                raise ValueError('Expected UTC CDF_EPOCH')
            t = cdflib.cdfepoch.to_datetime(cdf.varget('Timestamp'))
            if (len(t) != 86400 or not np.all(np.diff(t) > np.timedelta64(0,'s'))
                    or str(t[0])[:10] != '2026-07-21' or str(t[-1])[:10] != '2026-07-21'):
                raise ValueError('Unexpected official time coverage')
            before = t < when
            result = dict(rows=len(t), before_origin_rows=int(before.sum()), source_SHA256=receipt['cdf_SHA256'],
                          native_first_UTC=str(t[0]), native_last_UTC=str(t[-1]))
            if product == 'SC_ADYN':
                for name, unit in [('dt_thr', 's'), ('f_thr', 'mN')]:
                    variable = cdf.varattsget(name)
                    if variable['UNITS'] != unit:
                        raise ValueError('Unexpected telemetry unit')
                    x = cdf.varget(name)
                    if not np.isfinite(x).all():
                        raise ValueError('Unexpected nonfinite platform field')
                    active = np.any(x > 0 if name=='dt_thr' else x != 0, axis=1)
                    result[name] = dict(description=variable['DESCRIPTION'], units=unit,
                        column_count=x.shape[-1], pre_origin_nonzero=int(np.count_nonzero(active & before)),
                        pre_origin_max_absolute_component=float(np.max(np.abs(x[before]))),
                        pre_origin_segments=groups(t, active & before),
                        grouping='Maximum 120 s between nonzero telemetry rows, not an event or thrust-duration definition')
            else:
                codes = cdf.varget('Maneuver_Id')
                result['maneuver_code_histogram_before_origin'] = dict(Counter(map(str, codes[before])))
                result['code_2_segments_before_origin'] = groups(t, (codes==2) & before)
                result['ORBMAN_input'] = next(v[0] for k, v in attrs.items()
                    if k.startswith('File_Name_') and 'AUXAORBMAN' in v[0])
                result['ORBMAN_present_in_workspace'] = any((ROOT/'data/raw').rglob(result['ORBMAN_input']+'*'))
                result['code_meaning'] = 'No version-matched authoritative mapping available'
            data[product] = result
    core.dump(safe(EX/'maneuver_evidence.json'), dict(products=data, official_telemetry=True,
              event_classification='UNCONFIRMED', impulse='UNKNOWN', official_event_log='NOT_OBTAINED',
              common_processing='V116 SP3 HDR lists both SC_ADYN and STRAATT as inputs. Not independent orbit truth.'))

    # The post-origin mean motion is a catalogue diagnostic only; never initialize from it.
    ts = [r for r in tle_rows(SOURCE) if r[0].epoch.utc.isot.startswith('2026-07-21T14:28:36')]
    later = [dict(epoch_UTC=tle.epoch.isot, archive_UTC=d['date_collected'], source=d['data_source'],
                  n_rev_day=float(tle.line2[52:63]), role='POST_ORIGIN_DIAGNOSTIC_ONLY') for tle,d in ts]
    core.dump(safe(EX/'post_origin_mean_motion.json'), later)
    samples = list(csv.DictReader((RES/'pre_origin_residual_samples.csv').open()))
    subset = [r for r in samples if r['date']=='20260721']
    midnight = np.datetime64('2026-07-21T00:00:00','ns')
    def hours(z):
        return float((np.datetime64(z,'ns')-midnight)/np.timedelta64(1,'h'))
    t = [hours(r['utc']) for r in subset]
    fig, axes = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
    for ax, name, label in zip(axes, ('A_m', 'semimajor_axis_delta_m'),
                               ('TLE − SP3 along-track (km)', 'TLE − SP3 semimajor axis (km)')):
        ax.plot(t, [float(r[name])/1000 for r in subset], color='#315d9b', marker='.', lw=1.4)
        for i,s in enumerate(data['SC_ADYN']['f_thr']['pre_origin_segments']):
            ax.axvspan(hours(s['first_UTC']), hours(s['last_UTC']), color='#be7333', alpha=.28,
                       label='Nonzero nominal thrust record segments' if i==0 else None)
        ax.set_ylabel(label)
    axes[0].legend(loc='upper left')
    axes[1].set_xlabel('Hours UTC on 2026-07-21')
    fig.tight_layout()
    fig.savefig(safe(RES/'initial_error_and_telemetry.png'), dpi=140)
    plt.close(fig)
    core.table(safe(EX/'hypothesis_evidence_matrix.csv'), [
        dict(hypothesis='Wrong satellite or damaged source', status='CHECKED_NO_INDICATION',
             evidence='NORAD 39452 checksums, L47, exact archive rows and frozen SHA checked', limitation='Original provider absolute accuracy not established'),
        dict(hypothesis='GPS/UTC or TLE epoch bookkeeping', status='CHECKED_NO_INDICATION',
             evidence='GPS−UTC 18 s from ERFA; independent decimal day parse; split UTC JD equals tsince',
             limitation='Manual second offsets are diagnostic only'),
        dict(hypothesis='TEME/GCRS implementation', status='CHECKED_NO_INDICATION',
             evidence='Manual GMST82/c2t06a and Astropy agree; round trip checked', limitation='Shared frozen IERS-B and standards'),
        dict(hypothesis='Ordinary TLE age as principal cause', status='NOT_SUPPORTED_AS_STANDALONE',
             evidence='Similar 10 h ages; July 21 residual still 498 m at 04:20 then grows sharply; all pre-origin variants materially disagree at t0',
             limitation='Only two diagnostic dates and finite archived lookback'),
        dict(hypothesis='Physical orbit evolution missing from pre-origin TLE', status='SUPPORTED',
             evidence='Official nominal thrust segments coincide with the emergence of about 2.5 km semimajor-axis and 13.8 km along-track differences',
             limitation='No official event log/class/impulse; SP3 HDR lists these platform products'),
        dict(hypothesis='SP3 absolute orbit or remaining shared model error', status='UNRESOLVED',
             evidence='Local SP3 kinematic checks agree; no independent navigation truth for this interval',
             limitation='No independent absolute validation or unique residual partition'),
    ])


def phase_drift():
    """Score a first-order mean-motion consistency check using the measured semimajor axes."""
    path = RES/'pre_origin_residual_samples.csv'
    with path.open() as stream:
        data = [r for r in csv.DictReader(stream)
                if r['date'] == '20260721' and r['utc'] >= '2026-07-21T04:20:02.000']
    if len(data) != 11 or data[-1]['utc'] != '2026-07-21T06:00:02.000':
        raise ValueError('Expected eleven unchanged 10-minute scoring samples')
    a,b = (np.array([float(r[column]) for r in data]) for column in ('TLE_state_a_m','SP3_a_m'))
    time = np.array([np.datetime64(r['utc'], 's') for r in data])
    seconds = (time-time[0])/np.timedelta64(1,'s')
    np.testing.assert_array_equal(seconds, np.arange(0,6001,600))
    rate = np.sqrt(EARTH_MU/a**3)-np.sqrt(EARTH_MU/b**3)
    approx = float(np.trapz(rate, seconds)*np.mean(b))
    actual = float(data[-1]['A_m'])-float(data[0]['A_m'])
    core.dump(safe(EX/'phase_drift_check.json'), dict(scoring_samples_sha256=core.sha(path),
        first_UTC=data[0]['utc'], last_UTC=data[-1]['utc'], samples=len(data),
        model='Mean SP3 osculating semimajor axis times integral of osculating angular-rate difference',
        estimated_along_change_m=approx, measured_along_change_m=actual,
        difference_m=actual-approx, independent_event_attribution=False,
        use='Scoring-only physical consistency diagnostic; uses the same SP3 and does not fit or propagate a state.'))


def score_pair():
    ex, raw, result = benchmark.PERF_EX, benchmark.PERF_RAW, benchmark.RES
    protocol = core.read_json(ex/'protocol.json')
    tracks, records = {}, []
    for method in protocol['order']:
        p = raw/f'full_{method}.npz'
        journal = p.with_suffix('.jsonl')
        receipt = core.read_json(ex/f'full_{method}.json')
        marker = core.read_json(ex/f'full_{method}_once.json')
        if (marker['protocol_sha256'] != core.sha(ex/'protocol.json')
                or core.sha(p) != receipt['trajectory_SHA256'] or core.sha(journal) != receipt['query_log_SHA256']
                or receipt['nfev'] != receipt['successful_rhs_density_queries']):
            raise ValueError('Run manifest or density count mismatch')
        check_journal(journal, receipt['nfev'])
        with np.load(p, allow_pickle=False) as z:
            np.testing.assert_array_equal(z['seconds'], v112.SECONDS)
            if v112.digest(z['states'][0]) != core.read_json(benchmark.BASE/'config.json')['initial_sha256']:
                raise ValueError('Wrong benchmark initial state')
            if not np.isfinite(z['drag']).all() or not (z['drag'][:,1] > 0).all():
                raise ValueError('Invalid output density')
            tracks[method] = z['states']
        rhs = receipt['nfev']
        g = receipt['gravity_path']
        d = receipt['drag_path']
        c = receipt['shared_transform']
        if rhs != receipt['repeats'] or rhs != g['calls'] or rhs != d['calls']:
            raise ValueError('Duplicate invocation counter mismatch')
        if c and (c['total_calls'], c['transform_calls'], c['cache_hits']) != (2*rhs, rhs, rhs):
            raise ValueError('Cache did not hit exactly the duplicate path')
        records.append(dict(method=method, core_s=receipt['core_s'], process_s=shell_seconds(raw/f'{method}.log'),
            rhs=rhs, accepted_steps=receipt['accepted_steps'], grav_frame_s=g['total_s'], drag_frame_s=d['total_s'],
            grav_frame_P95_s=g['p95_s'], drag_frame_P95_s=d['p95_s'], cache_hits=c['cache_hits'] if c else 0,
            full_transforms=c['transform_calls'] if c else 2*rhs,
            full_transform_s=c['transform_time_s'] if c else g['total_s']+d['total_s'],
            density_rhs_s=receipt['density_rhs']['total_s'], peak_RSS_MiB=receipt['peak_RSS_MiB'],
            trajectory_SHA256=receipt['trajectory_SHA256'], journal_SHA256=receipt['query_log_SHA256']))
    a,b = records
    identity = (a['trajectory_SHA256'] == b['trajectory_SHA256'] == protocol['historical_track']
                and a['journal_SHA256'] == b['journal_SHA256'] == protocol['historical_journal'])
    if not identity:
        raise ValueError('P0/P2 or V116 B0 hashes differ; investigate before accepting')
    if (a['rhs'], a['accepted_steps']) != (b['rhs'], b['accepted_steps']):
        raise ValueError('Solver count mismatch')
    scores, checks = equivalence(tracks['P0'], tracks['P2'], protocol['limits'])
    reduction = 100*(1-b['process_s']/a['process_s'])
    core.table(safe(result/'resources.csv'), records)
    core.dump(safe(ex/'acceptance.json'), dict(exact_V116_P0_P2_track_and_journal=identity,
        equivalence=scores, checks=checks, method_reduction_pct=reduction,
        method_speedup=a['process_s']/b['process_s'], core_speedup=a['core_s']/b['core_s'],
        numeric_pass=all(checks.values()), performance_pass=reduction>=protocol['target_pct'],
        default_engineering_candidate=identity and all(checks.values()) and reduction>=protocol['target_pct']))
    fig, axes = plt.subplots(1,2,figsize=(8,3.2))
    for ax, column, label in zip(axes, ('process_s', 'full_transforms'), ('Whole method (s)', 'Full RHS transformations')):
        ax.bar(['P0', 'P2'], [a[column], b[column]], color=['#315d9b','#168365'])
        ax.set_ylabel(label)
    fig.tight_layout()
    fig.savefig(safe(result/'cache_performance.png'), dpi=140)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope', choices=('platform','phase','pair'))
    scope = parser.parse_args().scope
    if scope == 'platform':
        platform_evidence()
    elif scope == 'phase':
        phase_drift()
    else:
        score_pair()
