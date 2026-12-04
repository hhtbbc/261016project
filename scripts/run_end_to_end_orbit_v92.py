"""Run the fixed Mar 24 replication using the V91 computation kernels."""
import argparse
import hashlib
import resource
import time

import numpy as np
from astropy.time import Time, TimeDelta

import run_end_to_end_orbit_v91 as v91

ROOT = v91.ROOT
TAG = 'end_to_end_orbit_prediction_v92'
EX, RES, RAW = (ROOT / parent / TAG for parent in ('experiments', 'results', 'data/raw'))
DAY = '2023-03-24'
HIST = np.datetime64(DAY + 'T01:00:00', 'ns')
START = DAY + 'T06:59:52.000'
END = DAY + 'T12:59:52.000'
SP3 = ROOT / ('data/raw/swarm_coordinate_orbit_readiness_v1/extracted/'
              'SW_OPER_SP3ACOM_2__20230323T235942_20230324T235942_0203.sp3')
CDF = ROOT / ('data/raw/fourcastden_swarm_observation_v1/extracted/'
              'SW_OPER_DNSAPOD_2__20230324T000000_20230324T235930_0301.cdf')
DRIVER = ROOT / 'configs/nrlmsis2023_gfz_frozen.json'
SHARED = ROOT / 'configs/provisional_common_force_model.json'
OLD = ROOT / 'experiments/end_to_end_orbit_prediction_v91'
CDF_SHA = '0cd8b0487fec7108b9f17947141db8416e2ddcd46ea5f975d712aceff74f3244'
SP3_SHA = 'd9dbb515ea99c2ec5db9ea8989e8b4c263790b049e923c47804edccc9ed54a83'
HDR_SHA = 'a93a8aa5ae0b4de71af88bba9c71a1bc681209786ea23ad13719f7d078d593e0'
OUT = np.arange(0, 21601, 60)
ORIGINAL_SLICE = v91.sampled_cdf


def read_observations(start, stop, ledger, *, stage, cutoff, freeze_path=None):
    if (v91.DAY, v91.CDF) != (DAY, CDF) or cutoff != np.datetime64(START, 'ns'):
        raise ValueError('Unregistered observation date, file or cutoff')
    if stage == 'history' and (start, stop) != (HIST, cutoff):
        raise ValueError('Unregistered historical interval')
    if stage == 'evaluation':
        if (start, stop) != (cutoff, np.datetime64(END, 'ns')) or freeze_path != EX/'frozen_calibration_parameters.json':
            raise ValueError('Unregistered evaluation interval or receipt')
        anchor = v91.load(EX/'calibration_freeze_identity.json')
        if v91.sha(freeze_path) != anchor['sha256']:
            raise ValueError('Calibration identity changed after freeze')
    data = ORIGINAL_SLICE(start, stop, ledger, stage=stage, cutoff=cutoff, freeze_path=freeze_path)
    expected = np.arange(120, 840) if stage == 'history' else np.arange(840, 1560)
    np.testing.assert_array_equal(data[0], expected)
    return data


def bind_v91():
    # Only change experiment bindings in this process. The V91 files and kernels stay intact.
    v91.EX, v91.RES, v91.RAW = EX, RES, RAW
    v91.DAY, v91.HIST, v91.CDF = DAY, HIST, CDF
    v91.sampled_cdf = read_observations


def register_assets():
    manifest = []
    add = lambda path, role, expected=None: v91.member(path, role, manifest, expected)
    add(SP3, 'Swarm-A 0203 reference', SP3_SHA)
    add(SP3.with_suffix('.HDR'), 'independent UTC anchor', HDR_SHA)
    add(CDF, 'fixed exposed 0301 file identity', CDF_SHA)
    for path in (DRIVER, SHARED, PathSelf, ROOT/'scripts/run_end_to_end_orbit_v91.py',
                 OLD/'experiment_config.json', OLD/'artifact_sha256.txt'):
        add(path, 'driver, code or protocol provenance')
    config = v91.load(SHARED)
    if v91.sha(SHARED) != v91.load(OLD/'experiment_config.json')['config_SHA256']:
        raise ValueError('H6 differs from V91')
    for rel, expected in config['implementation_sha256'].items():
        add(ROOT/rel, 'frozen H6 implementation', expected)
    folder, arrays, _ = v91.oldpaths(DAY)
    protected = v91.load(folder/'protected.json')
    fallback = v91.load(ROOT/'experiments/fourcastden_orbit_update_12h_v1/protected_runtime_v2.json')
    for axis in ('lat', 'lon', 'ilev'):
        path = ROOT/f'data/processed/static/{axis}.npy'
        rel = str(path.relative_to(ROOT))
        add(path, 'native grid axis', protected.get(rel) or fallback[rel])
    for hour in range(1, 14):
        path = folder/'data_view'/f'2023_03_24_{hour:02d}0000.npz'
        expected = (protected[str(path.resolve().relative_to(ROOT))] if hour < 8
                    else v91.load(folder/f'{path.stem}_download.json')['sha256'])
        add(path, 'author DEN/ZG and TLBC', expected)
    runtime_path = folder/f'{DAY}_Direct_runtime.json'
    runtime = v91.load(runtime_path)
    prefix = folder/f'{DAY}_Direct_prefix_gate.json'
    if v91.load(prefix)['first_six_states_inputs_scalars_raw_exact'] is not True or runtime['formal_forwards'] != 12:
        raise ValueError('Direct provenance check failed')
    add(prefix, 'exact Direct six-step prefix receipt')
    add(runtime_path, 'historical Direct costs and checkpoint identity')
    add(arrays/f'{DAY}_Direct.npz', 'saved 01–13 UTC open-loop Direct', runtime['result_sha256'])
    for path in sorted((ROOT/'data/raw/orbits/tle').glob('*.tle')) + [ROOT/'data/raw/meeting_sources/swarm_A_tle_202303.txt']:
        add(path, 'local historical TLE candidate')
    return manifest, config, runtime


def run():
    started = time.perf_counter()
    for path in (EX, RES, RAW):
        if path.resolve() != path or not path.is_dir():
            raise ValueError('V92 directories must exist inside the project')
    v91.dump(EX/'execution_once.json', dict(date=DAY, no_retry=True))
    bind_v91()
    manifest, config, archived = register_assets()
    v91.configure_time_data()
    orbit = v91.load_sp3_reference([SP3])
    header = {k: val for k, val in orbit.metadata['sources'][0].items() if k != 'path'}
    if (header['version'], orbit.frame, header['epochs']) != ('d', 'IGS20', 8640):
        raise ValueError('Unexpected SP3 version, frame or count')
    pivot = Time(DAY+'T07:00:00', scale='utc')
    idx = int(np.flatnonzero(orbit.times < pivot)[-1])
    epoch = orbit.times[idx]
    end = epoch + TimeDelta(21600, format='sec')
    if (epoch.isot, end.isot) != (START, END):
        raise ValueError('Unexpected GPS→UTC phase or arc extent')
    cutoff = np.datetime64(START, 'ns')
    output_times = epoch + TimeDelta(OUT, format='sec')
    if np.max(np.abs((orbit.times[idx:idx+2161:6] - output_times).sec)) > 1e-6:
        raise ValueError('Missing exact reference output times')
    p, velocity = v91.transform_state(orbit.positions_m[idx:idx+1], orbit.velocities_m_s[idx:idx+1],
                                     orbit.times[idx:idx+1], 'ITRS', 'GCRS')
    initial = np.r_[p[0], velocity[0]]
    v91.dump(EX/'common_initial_state_receipt.json', dict(UTC=START, reference_index=idx, frame=orbit.frame,
        sp3_SHA256=SP3_SHA, initial_vector_SHA256=hashlib.sha256(initial.astype('<f8').tobytes()).hexdigest(),
        gcrs_unit=['m','m/s'], native_exact_PV=True, after_t0_used_for_initialization=False, sp3_header=header))
    v91.dump(EX/'experiment_time_window.json', dict(start_UTC=START, end_UTC=END, duration_s=21600,
        output_interval_s=60, history=[DAY+'T01:00:00',DAY+'T06:59:30'],
        density_evaluation=[DAY+'T07:00:00',DAY+'T12:59:30']))
    v91.table(EX/'source_asset_manifest.csv', manifest)
    contract = v91.load(OLD/'experiment_config.json')
    contract.update(date=DAY, labels=contract['labels']+['ENGINEERING_REPLICATION'], AI_initial_UTC=DAY+'T01:00:00',
        duration_s=21600, cadence_s=60, t0_UTC=START, end_UTC=END, calibration_lambda=.5,
        source_asset_manifest_SHA256=v91.sha(EX/'source_asset_manifest.csv'),
        methods=dict(A='SGP4 eligible same-day TLE only',B='NRLMSIS 2.1',C='author TIE-GCM',
                     D='C with past-only scaling',E='saved open-loop Direct',F='E with past-only scaling'),
        metrics=dict(density='V91 own/common masks; 1/3/6 h prefixes and nonoverlapping segments',
                     orbit='361 exact P/V epochs; position, velocity and SP3-defined RAC'))
    v91.dump(EX/'experiment_config.json', contract)
    v91.dump(EX/'formal_gate_snapshot.json', v91.load(OLD/'formal_gate_snapshot.json'))
    ledger, failures, timing = [], {}, {}
    providers = v91.fields([], failures, timing)
    tick = time.perf_counter()
    drivers = v91.FrozenGfzDrivers(DRIVER)
    values = {}
    for hour in (6, 9, 12):
        sample = drivers.at(Time(DAY+f'T{hour:02d}:00:00', scale='utc'))
        values[str(hour)] = dict(Fobs_previous=sample.f107_previous_day,Fobs_average81=sample.f107a_centered81,Ap=sample.ap)
    v91.dump(EX/'msis_driver_coverage.json', dict(driver_SHA256=drivers.sha256,status='HINDCAST', bins=values))
    providers['B'] = v91.MsisDensityProvider(drivers, version='2.1')
    timing['B_driver_and_provider_init_s'] = time.perf_counter()-tick
    try:
        fit, freeze = v91.calibration(providers, cutoff, ledger, [], timing, failures)
        v91.dump(EX/'calibration_freeze_identity.json', dict(sha256=v91.sha(freeze), evaluation_reads=0))
        if set(providers) != {'B','C','E'} or set(fit) != {'D','F'}:
            raise ValueError('Required calibrated method matrix incomplete at preflight')
        query = v91.DensityQuery.from_itrs(epoch, orbit.positions_m[idx])
        for name, provider in providers.items():
            v91.TimedDensity(name, provider, 1.).density_kg_m3(query)
        print('PRECHECK', START, END, {k: f['applied_multiplier'] for k,f in fit.items()}, flush=True)
        force, frame = v91.CommonForceModel(epoch, 21600), v91.EarthFixedFrame(epoch)

        def guard():
            if time.perf_counter()-started > 10755 or resource.getrusage(resource.RUSAGE_SELF).ru_maxrss >= 4096*1024:
                raise RuntimeError('V92 resource limit')

        trajectories, stats = {}, {}
        for name in v91.ORDER:
            source = fit[name]['source'] if name in fit else name
            scale = fit[name]['applied_multiplier'] if name in fit else 1.
            print('BEGIN', name, flush=True)
            arc, report = v91.run_arc(name, providers[source], scale, initial, force, frame, OUT,
                                      config['numerics_tight'], guard)
            if arc is None:
                failures[name] = report
                print('FAILED', name, report, flush=True)
                continue
            np.testing.assert_array_equal(arc.states[0], initial)
            stats[name], trajectories[name] = report, arc.states
            np.savez_compressed(RAW/f'{name}_trajectory_local.npz', seconds=OUT, states=arc.states)
            print('END', name, report, flush=True)
        # Future P/V only enter the evaluation code below, after controlled propagation.
        ref = orbit.take_exact(output_times)
        run_sgp4(epoch, ref, trajectories, stats, failures)
        if trajectories:
            v91.evaluate_orbit(trajectories, stats, {}, ref, initial, OUT)
        v91.dump(RES/'v92_numerical_scope.json', dict(solver_path='V91 unmodified RK45 Tight kernel',
            short_repeated=False, prior_evidence='results/end_to_end_orbit_prediction_v91/numerical_validation.json',
            new_window_validation='time grid, all initial hashes, independent SP3/RAC evaluation'))
        v91.evaluate_density(providers, fit, cutoff, np.datetime64(END, 'ns'), ledger, freeze)
        timing.update(E_historical_preprocessing_s=archived['read_preprocess_s'],
                      E_historical_preprocessing_excluding_read_s=archived['preprocess_excluding_read_s'],
                      current_AI_inference_count=0, historical_TIE_same_task_generation_s=None,
                      end_to_end_speedup='END_TO_END_SPEEDUP_NOT_YET_MEASURED')
        v91.dump(EX/'preparation_costs.json', timing)
        v91.dump(EX/'run_summary.json', dict(completed=list(trajectories), wall_s=time.perf_counter()-started,
            peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, group_restarts=0,
            new_AI_forwards=0,new_TIE_runs=0))
        print('V92_COMPLETE', list(trajectories), flush=True)
    except Exception as exc:
        failures['run'] = dict(stage='preflight_or_execution', reason=str(exc))
        raise
    finally:
        if ledger:
            v91.table(EX/'data_access_ledger.csv', ledger)
        v91.dump(EX/'method_failure_log.json', failures)


def run_sgp4(epoch, ref, trajectories, stats, failures):
    from orbit.sgp4_baseline import parse_tle

    folder = ROOT/'data/raw/orbits/tle'
    records = v91.read_archive(ROOT/'data/raw/meeting_sources/swarm_A_tle_202303.txt')
    for path in sorted(folder.glob('*.tle')):
        lines = path.read_text().splitlines()
        records.extend(parse_tle(first, second) for first, second in zip(lines, lines[1:])
                       if first.startswith('1 39452') and second.startswith('2 39452'))
    eligible = [r for r in records if r.epoch.isot[:10] == DAY and r.epoch <= epoch]
    if not eligible:
        failures['A'] = dict(status='NOT_AVAILABLE', stage='historical_TLE',
            reason='No local Swarm-A NORAD 39452 TLE on March 24 at or before t0',
            latest_candidate_UTC=max(r.epoch.isot for r in records))
        return
    record = v91.select_before(eligible, epoch, allow_unverified_availability=True)
    tick = time.perf_counter()
    p, v, _ = v91.sgp4_propagate(record, ref.times)
    p, v = v91.transform_state(p, v, ref.times, 'TEME', 'GCRS')
    trajectories['A'] = np.c_[p,v]
    stats['A'] = dict(wall_s=time.perf_counter()-tick, epoch_UTC=record.epoch.isot,
                      availability='HISTORICAL_TLE_AVAILABILITY_UNVERIFIED')


PathSelf = ROOT/'scripts/run_end_to_end_orbit_v92.py'

if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
