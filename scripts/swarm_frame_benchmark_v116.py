"""Measure gravity/drag frame calls without changing the force or the integrator."""
import time

from astropy.time import Time
import numpy as np

from run_swarm_nonadjacent_validation_v116 import PERF_EX, PERF_RAW, ROOT, core, v112, v113, v114, v115


class Timer:
    def __init__(self, fn):
        self.fn = fn
        self.samples = []

    def __call__(self, *args):
        start = time.perf_counter()
        result = self.fn(*args)
        self.samples.append(time.perf_counter()-start)
        return result

    def stats(self, start=0, stop=None):
        samples = np.asarray(self.samples[start:stop])
        return dict(calls=len(samples), total_s=float(samples.sum()),
                    mean_s=float(samples.mean()) if len(samples) else None,
                    p95_s=float(np.percentile(samples, 95)) if len(samples) else None)


class PathAudit:
    """Match each drag call against the immediately preceding gravity input."""
    def __init__(self, gravity, drag):
        self.last = None
        self.matches = 0
        self.gravity = Timer(gravity.state_to_itrs)
        self.drag = Timer(drag.state_to_itrs)

    @staticmethod
    def key(t, r, v):
        return np.asarray([t, *r, *v], dtype='<f8').tobytes()

    def from_gravity(self, t, r, v):
        self.last = self.key(t, r, v)
        return self.gravity(t, r, v)

    def from_drag(self, t, r, v):
        self.matches += int(self.last == self.key(t, r, v))
        self.last = None
        return self.drag(t, r, v)


def propagate(method, phase):
    started = time.perf_counter()
    baseline = v115.WINDOW
    cfg = v114.frozen_config(baseline)
    cal = v114.calibration_for(baseline, cfg)
    protocol_path = PERF_EX/'protocol.json'
    proto = core.read_json(protocol_path)
    if (proto['config_sha256'] != core.sha(baseline.ex/'config.json')
            or proto['calibration_sha256'] != core.sha(baseline.ex/'calibration.json')
            or proto['RK45'] != v112.RK45 or proto['limits'] != v115.LIMITS):
        raise ValueError('Frozen inputs changed')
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
    density = v113.ScaledDensity(v113.baseline(cfg), cal['multiplier'])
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
