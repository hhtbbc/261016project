"""V117 sequential cache comparison on the frozen V116 July 21 B0."""
import argparse
import os
import platform
import subprocess
import time
from importlib.metadata import version
from pathlib import Path

from astropy.time import Time
import numpy as np

from run_swarm_nonadjacent_validation_v116 import EX as V116_EX, RAW as V116_RAW, ROOT, core, v112, v113, v115
from swarm_frame_benchmark_v116 import PathAudit, Timer

TAG = 'swarm_frame_cache_v117'
PERF_EX, PERF_RAW, RES = (ROOT/base/TAG for base in ('experiments', 'data/raw', 'results'))
BASE = V116_EX/'20260721'
RAW_BASE = V116_RAW/'20260721'
CACHE = 'src/orbit/shared_frame_cache.py'
THREADS = ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')


def validate(proto):
    cfg = core.read_json(BASE/'config.json')
    if (cfg['day'] != '20260721' or cfg['RK45'] != v112.RK45
            or v112.digest(cfg['GCRS_si']) != cfg['initial_sha256']
            or core.sha(BASE/'config.json') != proto['config_sha256']
            or core.sha(BASE/'B0_run.json') != proto['baseline_receipt_sha256']
            or core.sha(ROOT/CACHE) != proto['cache_sha256']
            or proto['limits'] != v115.LIMITS):
        raise ValueError('Frozen B0 or cache identity changed')
    for name, digest in proto['software_sha256'].items():
        if core.sha(ROOT/name) != digest:
            raise ValueError(f'Unexpected software change: {name}')
    if sorted(os.sched_getaffinity(0)) != [proto['cpu']] or any(os.getenv(k) != '1' for k in THREADS):
        raise ValueError('Expected frozen single CPU and thread settings')
    return cfg


def freeze():
    cpu, = os.sched_getaffinity(0)
    meta = core.read_json(V116_EX/'run_environment.json')['software_sha256']
    if core.sha(ROOT/CACHE) != meta[CACHE]:
        raise ValueError('Cache differs from V116')
    receipt = core.read_json(BASE/'B0_run.json')
    for suffix, key in (('npz', 'trajectory_SHA256'), ('jsonl', 'query_log_SHA256')):
        if core.sha(RAW_BASE/f'full_B0.{suffix}') != receipt[key]:
            raise ValueError('V116 raw B0 SHA mismatch')
    files = ('scripts/swarm_frame_benchmark_v117.py', 'scripts/swarm_frame_benchmark_v116.py',
             'scripts/run_swarm_density_orbit_replay_v95.py', 'src/orbit/drag.py', 'src/orbit/frames.py',
             'src/orbit/rk45_propagator.py')
    for name in files[1:]:
        if core.sha(ROOT/name) != meta[name]:
            raise ValueError(f'Inherited source changed: {name}')
    proto = dict(config_sha256=core.sha(BASE/'config.json'), baseline_receipt_sha256=core.sha(BASE/'B0_run.json'),
                 cache_sha256=core.sha(ROOT/CACHE), software_sha256={name:core.sha(ROOT/name) for name in files},
                 historical_track=receipt['trajectory_SHA256'], historical_journal=receipt['query_log_SHA256'],
                 limits=v115.LIMITS, RK45=v112.RK45, order=['P0','P2'], target_pct=20,
                 short_seconds=600, full_seconds=21600, cpu=cpu,
                 cpu_model=next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                                if line.startswith('model name')),
                 cpu_siblings=Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text().strip(),
                 python=platform.python_version(), packages={k:version(k) for k in ('astropy','numpy','scipy','pymsis','sgp4')},
                 logging='V95 original full RHS journal; identical per arm', scope='Existing July 21 B0, no new scientific window')
    validate(proto)
    core.dump(PERF_EX/'protocol.json', proto)


def propagate(method, phase):
    started = time.perf_counter()
    protocol_path = PERF_EX/'protocol.json'
    proto = core.read_json(protocol_path)
    cfg = validate(proto)
    for name, sha in cfg['assets'].items():
        if 'SP3ACOM' not in name and core.sha(ROOT/name) != sha:
            raise ValueError('Unverified propagation asset')
    core.configure_time_data()
    epoch = Time(cfg['window']['t0'].removesuffix('+00:00'), scale='utc')
    span = proto['full_seconds' if phase == 'full' else 'short_seconds']
    force = core.CommonForceModel(epoch, span)
    force.earth, _, gravity = v112.timed_earth(epoch, v112.kernel())
    earth = force.earth.frame
    # Remove V106's gravity frame timer here so both arms use exactly the same instrumentation.
    del earth.state_to_itrs
    drag_frame = core.EarthFixedFrame(epoch)
    cached = None
    if method == 'P2':
        from orbit.shared_frame_cache import SharedEarthFixedFrame
        cached = SharedEarthFixedFrame(earth)
        earth = drag_frame = cached
    audit = PathAudit(earth, drag_frame)

    class GravityFrame:
        state_to_itrs = staticmethod(audit.from_gravity)

    class DragFrame:
        state_to_itrs = staticmethod(audit.from_drag)

    force.earth.frame = GravityFrame()
    density = v113.baseline(cfg)
    density_timer = Timer(density.density_kg_m3)
    density.density_kg_m3 = density_timer
    initial = np.asarray(cfg['GCRS_si'])
    core.dump(PERF_EX/f'{phase}_{method}_once.json', dict(protocol_sha256=core.sha(protocol_path)))
    measurement = {}
    prep = time.perf_counter()-started

    def solver(*args, **kwargs):
        start = time.perf_counter()
        result = core.propagate(*args, **kwargs)
        measurement.update(core_s=time.perf_counter()-start, repeats=audit.matches,
                           gravity_path=audit.gravity.stats(), drag_path=audit.drag.stats(),
                           density_rhs=density_timer.stats(), gravity_kernel=gravity.stats(),
                           shared_transform=cached.stats() if cached else None)
        return result

    core.RAW = PERF_RAW
    core.run_arc(method, phase, solver, v112.RK45, epoch, initial, force, DragFrame(), lambda n, log: density, span)
    receipt = core.read_json(PERF_RAW/f'{phase}_{method}.json')
    with np.load(PERF_RAW/f'{phase}_{method}.npz', allow_pickle=False) as data:
        np.testing.assert_array_equal(data['seconds'], np.arange(0, span+1, 60))
        np.testing.assert_array_equal(data['states'][0], initial)
        if not np.isfinite(data['states']).all() or not (data['drag'][:, 1] > 0).all():
            raise ValueError('Invalid propagation state or output density')
    if receipt['nfev'] != receipt['successful_rhs_density_queries']:
        raise ValueError('Missing RHS density queries')
    core.dump(PERF_EX/f'{phase}_{method}.json', dict(receipt, **measurement, setup_s=prep,
                   worker_s=time.perf_counter()-started, output_density=density_timer.stats(receipt['nfev'])))


def run(command):
    if command == 'probe':
        propagate('P0', 'short')
    elif command == 'short':
        probe = core.read_json(PERF_EX/'short_P0.json')
        if not probe['repeats'] == probe['nfev'] == probe['gravity_path']['calls'] == probe['drag_path']['calls']:
            raise ValueError('Redundant full transforms not confirmed')
        propagate('P2', 'short')
        with np.load(PERF_RAW/'short_P0.npz') as baseline, np.load(PERF_RAW/'short_P2.npz') as candidate:
            diff = candidate['states']-baseline['states']
        pos = np.linalg.norm(diff[:, :3], axis=1)
        vel = np.linalg.norm(diff[:, 3:], axis=1)
        limits = v115.LIMITS
        passed = (np.sqrt(np.mean(pos**2)) <= limits['position_RMS_m'] and pos.max() <= limits['max_position_m']
                  and pos[-1] <= limits['terminal_position_m'] and vel.max() <= limits['max_velocity_m_s'])
        core.dump(PERF_EX/'preflight.json', dict(passed=bool(passed), max_position_m=float(pos.max()),
                                                max_velocity_m_s=float(vel.max())))
    else:
        if not core.read_json(PERF_EX/'preflight.json')['passed']:
            raise ValueError('Short arc gate failed')
        if command == 'P2' and not (PERF_EX/'full_P0.json').is_file():
            raise ValueError('P0 must precede P2')
        propagate(command, 'full')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=('freeze','probe','short','P0','P2'))
    args = ap.parse_args()
    for directory in (PERF_EX, PERF_RAW, RES):
        if directory.resolve() != directory or not directory.is_dir():
            raise ValueError('Expected physical project-local run directory')
    if args.command == 'freeze':
        freeze()
    else:
        run(args.command)
