"""Run V98 once per date from an audited, strictly pre-start TLE."""
import argparse
import hashlib
import re
import resource
import time
import traceback

import numpy as np
from astropy.time import Time, TimeDelta

import run_swarm_density_orbit_replay_v95 as prior
import run_swarm_density_orbit_replay_v96 as v96
from orbit.sgp4_baseline import parse_tle, propagate, read_archive, select_before

TAG = 'swarm_sgp4_rk45_comparison_v98'
ROOT = prior.ROOT
EX, RES, RAW = (ROOT / folder / TAG for folder in ('experiments', 'results', 'data/raw'))
SECONDS = np.arange(0, 21601, 60)


def select_tle(records, epoch):
    return select_before([record for record in records if record.epoch < epoch],
                         epoch, allow_unverified_availability=True)


def digest(state):
    return hashlib.sha256(np.asarray(state, dtype='<f8').tobytes()).hexdigest()


def run(date):
    epoch = Time(date + 'T06:59:52', scale='utc')
    archive = RAW / f'eth_{date}.json'
    records = read_archive(archive)
    source = 'ETH Satellite Database'
    metadata = {}
    if date == v96.JAN and not records:
        archive = RAW / 'satchecker_jan.json'
        response = prior.read_json(archive)
        if response['count'] != len(response['data']):
            raise ValueError('Incomplete SatChecker response')
        source = 'IAU CPS SatChecker / Space-Track'
        for item in response['data']:
            if item['data_source'] != 'spacetrack' or item['satellite_id'] != 39452:
                raise ValueError('Unexpected SatChecker source or satellite')
            record = parse_tle(item['tle_line1'], item['tle_line2'])
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC', item['epoch']):
                raise ValueError('Unexpected archive epoch format')
            if abs((record.epoch-Time(item['epoch'].removesuffix(' UTC'), scale='utc')).sec) > 1:
                raise ValueError('Archive epoch differs from TLE epoch')
            records.append(record)
            metadata[record.line1] = dict(archive_collection_utc=item['date_collected'],
                                          data_source=item['data_source'])
    tle = select_tle(records, epoch)
    meta = prior.read_json(v96.EX / f'{date}_inputs.json')
    for path, sha in prior.APPROVED.items():
        v96.verify(path, sha)
    paths = {key: ROOT / meta[key] for key in ('nodes', 'driver', 'sp3', 'CDF')}
    for key, path in paths.items():
        v96.verify(path, meta['nodes_SHA256' if key == 'nodes' else f'{key}_sha256'])
    v96.verify(paths['sp3'].with_suffix('.HDR'), meta['hdr_sha256'])
    with np.load(paths['nodes'], allow_pickle=False) as data:
        nodes = {key: data[key] for key in ('utc', 'obs', 'valid', 'ids')}
    grid = Time(nodes['utc'], scale='utc')

    def make_replay(log=None):
        return prior.AlongTrackDensityReplay(epoch, grid, nodes['obs'], nodes['valid'], nodes['ids'], log)

    make_replay().validate_span(0, 21600)
    options = prior.read_json(v96.EX / 'experiment_config.json')['RK45']
    times = epoch + TimeDelta(SECONDS, format='sec')
    output = RAW / date
    if output.resolve() != output:
        raise ValueError('Output directory resolves outside the expected location')
    output.mkdir(exist_ok=True)
    prior.dump(EX / f'{date}_execution_once.json', dict(date=date, tle_id=tle.archive_id,
                                                       no_retry=True, seconds=21600))
    try:
        tle_bytes = f'{tle.line1}\n{tle.line2}\n'.encode()
        with (output / 'selected.tle').open('xb') as handle:
            handle.write(tle_bytes)
        started = time.perf_counter()
        p, v, _ = propagate(tle, times)
        sgp4_wall = time.perf_counter() - started
        p_g, v_g = prior.transform_state(p, v, times, 'TEME', 'GCRS')
        samples = np.column_stack((p_g, v_g))
        wall = time.perf_counter() - started
        initial = samples[0].copy()
        prior.dump(EX / f'{date}_initial.json', dict(
            t0_utc=epoch.isot, end_utc=times[-1].isot, archive=source,
            archive_SHA256=prior.sha(archive), archive_id=tle.archive_id,
            candidate_epochs=[dict(id=r.archive_id, utc=r.epoch.isot) for r in records],
            tle_epoch_utc=tle.epoch.isot, age_hours=(epoch-tle.epoch).sec/3600,
            availability='AVAILABILITY_UNVERIFIED', tle_SHA256=hashlib.sha256(tle_bytes).hexdigest(),
            TEME_si=np.r_[p[0], v[0]].tolist(), GCRS_si=initial.tolist(), initial_SHA256=digest(initial),
            seconds=21600, output_step_s=60, sp3_role='evaluation only',
            norad=39452, archive_metadata=metadata.get(tle.line1, {}),
            density_nodes_SHA256=meta['nodes_SHA256'], driver_SHA256=meta['driver_sha256'],
            RK45=options))
        path = output / 'full_A.npz'
        with path.open('xb') as handle:
            np.savez_compressed(handle, seconds=SECONDS, states=samples)
        prior.dump(path.with_suffix('.json'), dict(method='A', phase='full', wall_s=wall,
            sgp4_only_wall_s=sgp4_wall, nfev=0, successful_rhs_density_queries=0,
            peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            trajectory_SHA256=prior.sha(path)))
        # Coverage validation only. No reference vector goes to the solver.
        prior.load_sp3_reference([paths['sp3']]).take_exact(times)
        force, frame = prior.CommonForceModel(epoch, 21600), prior.EarthFixedFrame(epoch)
        msis = prior.Msise00Provider(prior.FrozenGfzDrivers(paths['driver']))
        prior.RAW = output
        for method in ('B', 'C'):
            print('BEGIN', date, method, flush=True)
            prior.run_arc(method, 'full', prior.propagate, options, epoch, initial,
                          force, frame, lambda name, log: msis if name == 'B' else make_replay(log),
                          21600)
    except Exception:
        with (output / 'failure.txt').open('x') as handle:
            handle.write(traceback.format_exc())
        raise
    finally:
        prior.RAW = v96.V95_RAW


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('date', choices=(v96.MARCH, v96.JAN))
    args = parser.parse_args()
    prior.configure_time_data()
    run(args.date)
