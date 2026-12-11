"""Admit and run EGM2008 as the only changed force in the V102/V103 protocol."""
import argparse
import os
import resource
import time
import traceback

from astropy.time import Time
import numpy as np

import run_swarm_orbit_initial_adaptation_v104 as history
from orbit.gravity_degree40 import Degree40EarthGravity
from orbit.gravity_high_degree import HighDegreeEarthGravity, read_egm2008_prefix
from orbit.spherical_harmonics_gravity import GcrsSphericalHarmonicsForce, GM, RADIUS_M
from orbit.two_body import make_state_derivative
from prepare_high_degree_gravity_v105 import EX, RAW, ROOT, TAG

prior, core = history.prior, history.core
RES = ROOT / 'results' / TAG
LIBRARY = RAW / 'gravity_high_degree.so'
CONFIG = prior.read_json(EX / 'experiment_config.json')
DATES = CONFIG['windows']


def assets():
    receipt = prior.read_json(EX / 'gravity_source_receipt.json')
    coefficients = read_egm2008_prefix(ROOT / receipt['file'], receipt['sha256'])
    return receipt, coefficients


def baseline(date):
    origin = history.source_origin(date)
    _, old = history.sources(date)
    path = old / 'full_B.npz'
    receipt = prior.read_json(path.with_suffix('.json'))
    history.v98.v96.verify(path, receipt['trajectory_SHA256'])
    meta = prior.read_json(history.v98.RAW / date / 'full_A.json')
    history.v98.v96.verify(ROOT / origin['A_path'], meta['trajectory_SHA256'])
    history.v98.v96.verify(history.v98.RAW / date / 'selected.tle', origin['tle_sha256'])
    if history.SETTINGS != CONFIG['rk45']:
        raise ValueError('Frozen RK45 mismatch')
    with np.load(path, allow_pickle=False) as track:
        np.testing.assert_array_equal(track['seconds'], core.OUTPUT)
        np.testing.assert_array_equal(track['states'][0], origin['initial'])
        return origin, track['states'], receipt


class Measured:
    def __init__(self, function):
        self.function = function
        self.elapsed = []

    def __call__(self, *arguments):
        started = time.perf_counter()
        result = self.function(*arguments)
        self.elapsed.append(time.perf_counter()-started)
        return result

    def stats(self):
        return dict(count=len(self.elapsed), mean_s=float(np.mean(self.elapsed)),
                    P95_s=float(np.percentile(self.elapsed, 95)))


def configured_forces(origin, model, span):
    epoch = Time(origin['t0'], scale='utc')
    force = prior.CommonForceModel(epoch, span)
    force.earth = Measured(GcrsSphericalHarmonicsForce(epoch, model))
    fixed = prior.EarthFixedFrame(epoch)
    msis = core.physical_baseline(origin)
    msis_elapsed = Measured(msis.density_kg_m3)
    msis.density_kg_m3 = msis_elapsed
    return epoch, force, fixed, msis, msis_elapsed


def pole_reference(model, radius, sign):
    # P_n(±1) and P'_n(±1); only m=0 radial and m=1 horizontal survive.
    radial = 0.
    horizontal = np.zeros(2)
    for n in range(model.degree+1):
        factor = (RADIUS_M/radius)**n * np.sqrt(2*n+1) * sign**n
        radial += (n+1)*factor*model.coefficients[n, 0][0]
        if n and model.order:
            horizontal += (sign*factor*np.sqrt(n*(n+1)/2)
                           * np.array(model.coefficients[n, 1]))
    return GM/radius**2*np.r_[horizontal, -sign*radial]


def validation():
    from test_spherical_harmonics_gravity import external_reference

    for file, digest in prior.read_json(ROOT/'configs/spherical_reference.json')['binary_sha256'].items():
        history.v98.v96.verify(ROOT/file, digest)
    source, coefficients = assets()
    legacy = Degree40EarthGravity()
    new40 = HighDegreeEarthGravity(40, 40, coefficients, LIBRARY)
    if new40.coefficients != legacy.coefficients:
        raise ValueError('Frozen coefficient mismatch')
    radius = RADIUS_M + 470000.
    def sample(latitude, longitude):
        lat, lon = np.deg2rad([latitude,longitude])
        return radius*np.array([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)])
    points = [sample(lat, lon) for lat,lon in [(0,0),(0,180),(43,120),(-52,-45),(75,88),(89.9,12),(-89.9,51)]]
    poles = [np.array([0.,0.,sign*radius]) for sign in (1,-1)]
    representatives = []
    for date in DATES:
        origin, states, _ = baseline(date)
        frame = prior.EarthFixedFrame(Time(origin['t0'], scale='utc'))
        for t, state in zip(core.OUTPUT[::60], states[::60]):
            representatives.append(frame.state_to_itrs(t,state[:3],state[3:])[1])
    points.extend(representatives)
    regression, potential = [], []
    for p in points + poles:
        u,a = new40.evaluate_itrs(p)
        u0,a0 = legacy.evaluate_itrs(p)
        regression.append(float(np.linalg.norm(a-a0)))
        potential.append(abs(float(u-u0)))
    if max(regression)>CONFIG['regression_acc_abs_m_s2'] or max(potential)>CONFIG['regression_potential_abs_m2_s2']:
        raise ValueError('Compiled degree-40 regression failed')
    results = {}
    def timing(model, repeats):
        measured = Measured(model.acceleration_itrs)
        for _ in range(repeats):
            for p in representatives:
                measured(p)
        return measured.stats()
    micro = {'legacy_40':timing(legacy, 4),'normalized_40':timing(new40, 12)}
    selected = None
    for degree in (90, 60):
        if degree>source['degree']:
            continue
        model = HighDegreeEarthGravity(degree, degree, coefficients, LIBRARY)
        references = [np.linalg.norm(model.acceleration_itrs(p)-external_reference(model,p)) for p in points]
        analytic = [np.linalg.norm(model.acceleration_itrs(p)-pole_reference(model,radius,sign))
                    for p,sign in zip(poles,(1,-1))]
        signal = np.sqrt(np.mean([np.linalg.norm(model.acceleration_itrs(p)-new40.acceleration_itrs(p))**2
                                  for p in representatives]))
        error = max(references+analytic)
        if error>CONFIG['reference_acc_abs_m_s2'] or error>CONFIG['acc_relative_to_40_high_signal']*signal:
            raise ValueError(f'Degree {degree} failed independent validation: {error}')
        micro[f'normalized_{degree}'] = timing(model, 12)
        origin, states, _ = baseline(DATES[0])
        epoch, force, frame, msis, _ = configured_forces(origin, model, core.SPAN)
        rhs = Measured(make_state_derivative((force, prior.DragForce(frame, msis, prior.DragProperties(400.,1.,2.2,'V105 frozen synthetic aero')))))
        for _ in range(4):
            for t,state in zip(core.OUTPUT[::12],states[::12]):
                rhs(t,state)
        projection = rhs.stats()['mean_s']*CONFIG['rhs_count_for_projection']
        results[str(degree)] = dict(reference_max_m_s2=float(max(references)), pole_max_m_s2=float(max(analytic)),
                                    signal_RMS_m_s2=float(signal), full_rhs=rhs.stats(), projected_arc_s=projection)
        if projection<=CONFIG['projected_wall_limit_s_per_arc']:
            selected = degree
            break
    if selected is None:
        raise ValueError('No preregistered degree satisfies resource budget')
    prior.dump(EX/'gravity_validation.json',dict(degree=selected, source_sha256=source['sha256'],
        binary_sha256=prior.sha(LIBRARY), kernel_sha256=prior.sha(ROOT/'src/orbit/gravity_high_degree.c'),
        legacy40_acceleration_max_m_s2=max(regression), legacy40_potential_max_m2_s2=max(potential),
        reference='Frozen SHTOOLS 4.14.1 MakeGravGridPoint, no centrifugal force; exact poles independently via Legendre endpoint limits',
        off_pole_points=len(points), exact_poles=len(poles), microbenchmarks=micro, by_degree=results,
        peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    print('FROZEN DEGREE',selected,results,flush=True)


def execute(date, short):
    started = time.perf_counter()
    validated = prior.read_json(EX/'gravity_validation.json')
    history.v98.v96.verify(LIBRARY, validated['binary_sha256'])
    source, coefficients = assets()
    if source['sha256']!=validated['source_sha256']:
        raise ValueError('Validated coefficients changed')
    origin, _, _ = baseline(date)
    degree = validated['degree']
    stage = 'short' if short else date
    local = RAW / stage
    if local.resolve()!=local:
        raise ValueError('Invalid run output directory')
    local.mkdir(exist_ok=True)
    prior.RAW = local
    if not short and not prior.read_json(EX/'short_check.json')['passed']:
        raise ValueError('Short gate not passed')
    prior.dump(EX/f'{stage}_once.json',dict(degree=degree, initial_sha256=origin['initial_sha256'],
                                          config_sha256=prior.sha(EX/'experiment_config.json'), no_retry=True))
    method = f'B{degree}'
    initial = np.asarray(origin['initial'])
    init_start = time.perf_counter()
    model = HighDegreeEarthGravity(degree, degree, coefficients, LIBRARY)
    init_wall = time.perf_counter()-init_start
    prior_setup = time.perf_counter()-started
    span = CONFIG['short_arc_s'] if short else core.SPAN
    epoch, force, frame, msis, density = configured_forces(origin, model, span)
    factory = lambda name, log: msis
    if short:
        rk = prior.run_arc(method,'short_rk45',prior.propagate,CONFIG['rk45'],
                           epoch,initial,force,frame,factory,span)
        dop_settings = prior.read_json(history.v98.v96.EX/'experiment_config.json')['DOP853']
        dop = prior.run_arc(method,'short_dop853',prior.dop853_segment,dop_settings,
                            epoch,initial,force,frame,factory,span)
        difference = float(np.max(np.linalg.norm(rk[:,:3]-dop[:,:3], axis=1)))
        gate = CONFIG['short_rk45_dop853_limit_m']
        prior.dump(EX/'short_check.json',dict(date=date, span_s=span, max_difference_m=difference,
                                            threshold_m=gate, passed=difference<=gate))
        if difference>gate:
            raise ValueError('Short RK45/DOP853 gate failed')
    else:
        prior.run_arc(method,'full',prior.propagate,CONFIG['rk45'],epoch,initial,force,frame,factory,span)
        receipt = prior.read_json(local/f'full_{method}.json')
        if len(force.earth.elapsed)!=receipt['nfev'] or len(density.elapsed)!=receipt['nfev']+len(core.OUTPUT):
            raise ValueError('Query count mismatch')
        prior.dump(EX/f'{date}_propagation.json',dict(receipt, initial_sha256=origin['initial_sha256'],
                   gravity=force.earth.stats(), density=density.stats(), coefficient_setup_wall_s=prior_setup,
                   model_initialization_wall_s=init_wall, worker_wall_s=time.perf_counter()-started,
                   load_average_at_finish=os.getloadavg(), cpu_affinity_count=len(os.sched_getaffinity(0))))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['validate','short',*DATES])
    args = parser.parse_args()
    prior.configure_time_data()
    try:
        if args.stage=='validate':
            validation()
        else:
            execute(DATES[0] if args.stage=='short' else args.stage, args.stage=='short')
    except Exception:
        with (RAW/f'{args.stage}_failure.txt').open('x') as handle:
            handle.write(traceback.format_exc())
        raise
