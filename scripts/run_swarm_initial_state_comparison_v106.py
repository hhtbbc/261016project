"""Same-density and same-H6 orbit comparisons with controlled initial states."""
import argparse
import os
import time
import traceback

from astropy.time import Time, TimeDelta
import numpy as np

from atmosphere.fourcastden_density import FourCastDENDensity, HEIGHT_SOURCE
from orbit.gravity_degree40 import Degree40EarthGravity
from orbit.gravity_high_degree import HighDegreeEarthGravity
from orbit.spherical_harmonics_gravity import GcrsSphericalHarmonicsForce
from orbit.two_body import make_state_derivative
import run_swarm_high_degree_gravity_v105 as gravity
import prepare_swarm_ai_fields_v102 as fields

ROOT, prior, history, core = gravity.ROOT, gravity.prior, gravity.history, gravity.core
TAG = 'swarm_initial_state_comparison_v106'
EX, RES, RAW = (ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
CONFIG = prior.read_json(EX/'experiment_config.json')
DATES = CONFIG['dates']


def reference(date):
    meta = prior.read_json(history.v98.v96.EX/f'{date}_inputs.json')
    path = ROOT/meta['sp3']
    history.v98.v96.verify(path, meta['sp3_sha256'])
    history.v98.v96.verify(path.with_suffix('.HDR'), meta['hdr_sha256'])
    return prior.load_sp3_reference([path]), meta


def freeze_states():
    receipts = {}
    for date in DATES:
        origin, _, _ = gravity.baseline(date)
        epoch = Time(origin['t0'], scale='utc')
        started = time.perf_counter()
        ref, meta = reference(date)
        row = ref.take_exact(Time([epoch]))
        read_wall = time.perf_counter()-started
        started = time.perf_counter()
        position, velocity = prior.transform_state(row.positions_m,row.velocities_m_s,row.times,'ITRS','GCRS')
        pv = np.r_[position[0],velocity[0]]
        frame_wall = time.perf_counter()-started
        version = 92 if date=='2023-03-24' else 91
        historic = prior.read_json(ROOT/f'experiments/end_to_end_orbit_prediction_v{version}/common_initial_state_receipt.json')
        digest = history.v98.digest(pv)
        if digest != historic['initial_vector_SHA256'] or ref.frame!='IGS20':
            raise ValueError('SP3 t0 historical state or frame changed')
        ai = prior.read_json(history.sources(date)[0]/'D_field.json')
        receipts[date] = dict(t0=origin['t0'],I0=dict(state=origin['initial'],sha256=origin['initial_sha256'],
            tle_sha256=origin['tle_sha256'],tle_epoch=origin['tle_epoch'],availability='AVAILABILITY_UNVERIFIED'),
            I2=dict(state=pv.tolist(),sha256=digest,sp3_sha256=meta['sp3_sha256'],
                original_frame='IGS20',original_time_system='GPS',reference_point='CoM product contract',
                original_PV_SI=np.r_[row.positions_m[0],row.velocities_m_s[0]].tolist(),age_s=0,
                covariance=None,read_and_extract_s=read_wall,coordinate_transform_s=frame_wall,
                labels=['SP3_REFERENCE_INITIAL_STATE','ORACLE_INITIALIZATION_DIAGNOSTIC','CONDITIONAL_HINDCAST']),
            D2_reuse=dict(eligible=False,historical_version=version,prediction_sha256=ai['prediction_sha256'],
                required_prepared_sha256=ai['prepared_sha256'],
                reason='Previous D equivalent (method E) has no original trajectory SHA anchor and direct native construction differs from V102/V103 SI serialization path; exact prepared-field identity unproven.'))
    prior.dump(EX/'initial_state_receipts.json',receipts)


def timed_earth(epoch, model):
    component = GcrsSphericalHarmonicsForce(epoch,model)
    rotation = gravity.Measured(component.frame.state_to_itrs)
    component.frame.state_to_itrs = rotation
    acceleration = gravity.Measured(component.model.acceleration_itrs)
    component.model.acceleration_itrs = acceleration
    return component,rotation,acceleration


def kernel():
    receipt = prior.read_json(gravity.EX/'gravity_validation.json')
    history.v98.v96.verify(gravity.LIBRARY,receipt['binary_sha256'])
    source,coefficients = gravity.assets()
    if source['sha256']!=receipt['source_sha256']:
        raise ValueError('Unvalidated gravity coefficient source')
    return HighDegreeEarthGravity(40,40,coefficients,gravity.LIBRARY)


def compare_kernel():
    freeze_states()
    date = DATES[0]
    origin, track, _ = gravity.baseline(date)
    pv = np.array(prior.read_json(EX/'initial_state_receipts.json')[date]['I2']['state'])
    epoch = Time(origin['t0'],scale='utc')
    legacy = Degree40EarthGravity()
    gate = CONFIG['compiled_regression']
    span = gate['span_s']
    msis = core.physical_baseline(origin)
    frame = prior.EarthFixedFrame(epoch)
    drag = prior.DragForce(frame,msis,prior.DragProperties(400.,1.,2.2,'V106 frozen synthetic aero'))
    try:
        model = kernel()
        if model.coefficients!=legacy.coefficients:
            raise ValueError('Coefficient parity failed')
        forces = [prior.CommonForceModel(epoch,span) for _ in range(2)]
        forces[1].earth = GcrsSphericalHarmonicsForce(epoch,model)
        endpoints = [(t,track[t//60]) for t in (0,60,120)]
        error = max(np.linalg.norm(forces[0](t,s[:3],s[3:])-forces[1](t,s[:3],s[3:])) for t,s in endpoints)
        arcs = [prior.propagate(make_state_derivative((force,drag)),pv[:3],pv[3:],
                                (0.,float(span)),np.arange(0,span+1,60),**CONFIG['RK45']) for force in forces]
        delta = arcs[1].states-arcs[0].states
        pmax = float(np.linalg.norm(delta[:,:3],axis=1).max())
        vmax = float(np.linalg.norm(delta[:,3:],axis=1).max())
        passed = error<=gate['probe_force_m_s2'] and pmax<=gate['position_m'] and vmax<=gate['velocity_m_s']
        result = dict(passed=passed,full_force_max_m_s2=float(error),position_max_m=pmax,
                      velocity_max_m_s=vmax, identical_coefficients=True,
                      kernel_binary_sha256=prior.sha(gravity.LIBRARY))
    except (OSError,ValueError,RuntimeError) as error:
        result = dict(passed=False,reason=str(error))
    prior.dump(EX/'kernel_regression.json',dict(result,actual_implementation='compiled40' if result['passed'] else 'legacy40'))
    print(result,flush=True)


def direct(date):
    ex, raw = history.sources(date)
    receipt = prior.read_json(ex/'D_field.json')
    path = raw/'direct_prepared.npz'
    history.v98.v96.verify(path,receipt['prepared_sha256'])
    with np.load(path,allow_pickle=False) as data:
        epochs = [date+f'T{hour:02d}:00:00' for hour in range(1,14)]
        model = FourCastDENDensity(epochs,data['lat'],data['lon'],data['rho_si']/1000.,data['zg'],
            source='Direct',height_source=HEIGHT_SOURCE,valid_columns=data['valid'],
            provenance=dict(prediction_SHA256=receipt['prediction_sha256'],future_reference_ZG_used=False))
    return model


def run(date, method):
    started = time.perf_counter()
    origin, _, _ = gravity.baseline(date)
    epoch = Time(origin['t0'],scale='utc')
    states = prior.read_json(EX/'initial_state_receipts.json')[date]
    case = states[f'I{method[-1]}']
    initial = np.array(case['state'])
    if history.v98.digest(initial)!=case['sha256']:
        raise ValueError('Initial vector differs from frozen receipt')
    local = RAW/date
    if local.resolve()!=local:
        raise ValueError('Invalid project output path')
    local.mkdir(exist_ok=True)
    prior.RAW = local
    prior.dump(EX/f'{date}_{method}_once.json',dict(initial_sha256=case['sha256'],no_retry=True))
    compiled = prior.read_json(EX/'kernel_regression.json')['passed']
    force = prior.CommonForceModel(epoch,core.SPAN)
    force.earth, rotation, accel = timed_earth(epoch,kernel() if compiled else force.earth.model)
    frame = prior.EarthFixedFrame(epoch)
    density_started = time.perf_counter()
    model = direct(date) if method[0]=='D' else core.physical_baseline(origin)
    density_init = time.perf_counter()-density_started
    queried = None
    class DensityTimer:
        def __init__(self,provider):
            self.query = gravity.Measured(provider.density_kg_m3)
        def density_kg_m3(self,query):
            return self.query(query)
    def provider(_,log):
        nonlocal queried
        queried = DensityTimer(fields.AuditedProvider(model,log,1.) if method[0]=='D' else model)
        return queried
    prior.run_arc(method,'full',prior.propagate,CONFIG['RK45'],epoch,initial,force,frame,provider,core.SPAN)
    raw = prior.read_json(local/f'full_{method}.json')
    if (len(accel.elapsed),len(rotation.elapsed),len(queried.query.elapsed)) != (raw['nfev'],raw['nfev'],raw['nfev']+361):
        raise ValueError('Timing audit count mismatch')
    prior.dump(EX/f'{date}_{method}_run.json',dict(raw,initial_sha256=case['sha256'],kernel='compiled40' if compiled else 'legacy40',
        transform=rotation.stats(),gravity=accel.stats(),density=queried.query.stats(),density_init_s=density_init,
        wall_s_full_worker=time.perf_counter()-started,load_average_at_finish=os.getloadavg()))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare',*DATES])
    parser.add_argument('method',choices=['B1','D1','B2','D2'],nargs='?')
    args = parser.parse_args()
    prior.configure_time_data()
    try:
        if args.command=='prepare':
            compare_kernel()
        else:
            run(args.command,args.method)
    except Exception:
        with (RAW/f'{args.command}_{args.method}_failure.txt').open('x') as handle:
            handle.write(traceback.format_exc())
        raise
