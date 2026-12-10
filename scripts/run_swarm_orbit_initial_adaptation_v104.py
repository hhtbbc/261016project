"""Prepare historical TLE-only adapted states and one-shot B1/D1 arcs."""
import argparse
import time
import traceback

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_ai_density_orbit_v102 as core
import prepare_swarm_ai_fields_v102 as fields
from atmosphere.fourcastden_density import FourCastDENDensity, HEIGHT_SOURCE
from orbit.drag import DragForce, DragProperties
from orbit.historical_initial_adaptation import (FIT,HOLDOUT,BOUNDS,SCALE,MAX_UPDATES,MAX_CONDITION,
    adapt,central_position_jacobian,position_rms)
from orbit.sgp4_baseline import parse_tle, propagate
from orbit.spherical_harmonics_gravity import GM
from orbit.two_body import make_state_derivative

ROOT,prior,v98=core.ROOT,core.prior,core.v98
TAG='swarm_orbit_initial_adaptation_v104'
EX,RES,RAW=(ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
DATES={'2023-03-24':102,'2023-01-04':103}
FIT_WALL_LIMIT=900
SETTINGS=prior.read_json(v98.v96.EX/'experiment_config.json')['RK45']


def sources(date):
    tag=f'swarm_ai_density_orbit_v{DATES[date]}'
    return ROOT/'experiments'/tag,ROOT/'data/raw'/tag


def source_origin(date):
    path,_=sources(date)
    origin=prior.read_json(path/'common_initial.json')
    if origin['t0']!=date+'T06:59:52' or v98.digest(origin['initial'])!=origin['initial_sha256']:
        raise ValueError('Original initial or origin corrupted')
    config=prior.read_json(path/'experiment_config.json')
    if config['RK45']!=SETTINGS or config['aero']!=dict(mass_kg=400,Cd=2.2,area_m2=1,wind='zero ITRS'):
        raise ValueError('Original numerics or aerodynamics differ')
    driver=ROOT/origin.get('driver_path','configs/nrlmsis2023_gfz_frozen.json')
    v98.v96.verify(driver,origin['driver_sha256'])
    v98.v96.verify(prior.H6,prior.APPROVED[prior.H6])
    for name,sha in prior.read_json(prior.H6)['implementation_sha256'].items():
        v98.v96.verify(ROOT/name,sha)
    return origin


def prepare(date,local):
    started=time.perf_counter()
    origin=source_origin(date)
    epoch=Time(origin['t0'],scale='utc')
    tle_path=v98.RAW/date/'selected.tle'
    v98.v96.verify(tle_path,origin['tle_sha256'])
    tle=parse_tle(*tle_path.read_text().splitlines())
    seconds=np.r_[FIT,HOLDOUT]
    times=epoch+TimeDelta(seconds,format='sec')
    if not tle.epoch<times[0] or times[-1]!=epoch or tle.epoch.isot!=origin['tle_epoch']:
        raise ValueError('Historical pseudo observations violate temporal cutoff')
    prior.dump(EX/f'{date}_fit_once.json',dict(t0=origin['t0'],fit_bounds_s=[int(FIT[0]),int(FIT[-1])],
        heldout_bounds_s=[int(HOLDOUT[0]),int(HOLDOUT[-1])],initial_component_bounds_SI=BOUNDS.tolist(),
        normalized_step_scale_SI=SCALE.tolist(),max_updates=MAX_UPDATES,max_condition=MAX_CONDITION,
        fit_wall_limit_s=FIT_WALL_LIMIT,historical_source='SGP4_PSEUDO_OBSERVATIONS',no_retry=True,
        optimizer='bounded linearized position LS using central STM on exact H6 baseline'))
    started_sgp4=time.perf_counter()
    p,v,_=propagate(tle,times)
    p,v=prior.transform_state(p,v,times,'TEME','GCRS')
    pseudo=np.column_stack((p,v))
    np.testing.assert_allclose(pseudo[-1],origin['initial'],atol=1e-8,rtol=0)
    sgp4_time=time.perf_counter()-started_sgp4
    with (local/'pseudo_history.npz').open('xb') as handle:
        np.savez(handle,seconds=seconds,states=pseudo)
    integrals=[]
    msis=core.physical_baseline(origin)

    def historical_arc(state,grid,left,right,label):
        subepoch=epoch+TimeDelta(left,format='sec')
        force=prior.CommonForceModel(subepoch,right-left)
        fixed=prior.EarthFixedFrame(subepoch)
        drag=prior.DragForce(fixed,msis,prior.DragProperties(400.,1.,2.2,'V104 identical synthetic aero'))
        derivative=make_state_derivative((force,drag))
        relative=grid-left
        def guard(t,y):
            if time.perf_counter()-started>FIT_WALL_LIMIT:
                raise RuntimeError('Fit resource wall budget exceeded')
            return derivative(t,y)
        arc=prior.propagate(guard,state[:3],state[3:],(0.,float(right-left)),relative,**SETTINGS)
        dense=arc.dense_solution
        arc.dense_solution=lambda t:dense(np.asarray(t)-left)
        item=dict(label=label,seconds=[int(left),int(right)],elapsed_s=arc.statistics['elapsed_s'],
                  nfev=arc.statistics['nfev'])
        integrals.append(item)
        print(date,item,flush=True)
        return arc

    def fit_arc(state,grid):
        return historical_arc(state,grid,FIT[0],FIT[-1],'exact_H6_position_fit')

    fixed_state,baseline,adapted,trace,status=adapt(FIT,pseudo[:len(FIT)],fit_arc,
        lambda solution,grid:central_position_jacobian(solution,grid,GM))
    fit_time=time.perf_counter()-started-sgp4_time
    prior.dump(EX/f'{date}_historical_fit_state.json',dict(state=fixed_state.tolist(),trace=trace,status=status,
        fit_initial_guess=pseudo[0].tolist(),fit_initial_delta=(fixed_state-pseudo[0]).tolist(),
        history_record_sha256=prior.sha(local/'pseudo_history.npz'),sgp4_wall_s=sgp4_time,
        fit_preparation_and_optimization_wall_s=fit_time,exact_fit_integrations=len(integrals)))
    direct_hold=historical_arc(baseline.states[-1],HOLDOUT,FIT[-1],0,'same_start_direct_holdout')
    adapted_hold=historical_arc(adapted.states[-1],HOLDOUT,FIT[-1],0,'adapted_holdout')
    restart_hold=historical_arc(pseudo[len(FIT)-1],HOLDOUT,FIT[-1],0,'holdout_start_TLE_state_control')
    state=adapted_hold.states[-1]
    difference=state-pseudo[-1]
    if np.linalg.norm(difference[:3])>10000 or np.linalg.norm(difference[3:])>15:
        raise ValueError('Adapted t0 outside frozen plausibility bounds')
    rows=[]
    raw=np.vstack((baseline.states,direct_hold.states))
    fitted=np.vstack((adapted.states,adapted_hold.states))
    for i,s in enumerate(seconds):
        p=pseudo[i]
        norm=lambda a:float(np.linalg.norm(a))
        rows.append(dict(seconds=int(s),segment='fit' if s<=FIT[-1] else 'holdout',
            direct_m=norm(raw[i,:3]-p[:3]),adapted_m=norm(fitted[i,:3]-p[:3]),
            restart_control_m=None if s<=FIT[-1] else norm(restart_hold.states[i-len(FIT),:3]-p[:3]),
            direct_velocity_m_s=norm(raw[i,3:]-p[3:]),adapted_velocity_m_s=norm(fitted[i,3:]-p[3:]),
            restart_control_velocity_m_s=None if s<=FIT[-1] else norm(restart_hold.states[i-len(FIT),3:]-p[3:])))
    prior.table(RES/f'{date}_history.csv',rows)
    fit_eval,hold_eval=pseudo[:len(FIT)],pseudo[len(FIT):]
    def velocity(arc,truth):
        return float(np.sqrt(np.mean(np.sum((arc.states[:,3:]-truth[:,3:])**2,axis=1))))
    prior.dump(EX/f'{date}_adapted_initial_state.json',dict(initial=state.tolist(),initial_sha256=v98.digest(state),
         raw_initial_sha256=origin['initial_sha256'],tle_sha256=origin['tle_sha256'],t0=origin['t0'],
         delta_state_SI=difference.tolist(),status=status,integrals=integrals,fit_history_max_utc=times[len(FIT)-1].isot,
         held_out_max_utc=times[-1].isot,fit_RMS_m=[position_rms(x.states,fit_eval) for x in (baseline,adapted)],
         holdout_RMS_m=[position_rms(x.states,hold_eval) for x in (direct_hold,adapted_hold,restart_hold)],
         holdout_velocity_RMS_m_s=[velocity(x,hold_eval) for x in (direct_hold,adapted_hold,restart_hold)],
         preparation_wall_s=time.perf_counter()-started,contains_future_labels=False))


def official(date,method,local):
    started=time.perf_counter()
    origin=source_origin(date)
    source,raw=sources(date)
    frozen=prior.read_json(EX/f'{date}_adapted_initial_state.json')
    initial=np.array(frozen['initial'])
    if v98.digest(initial)!=frozen['initial_sha256'] or frozen['raw_initial_sha256']!=origin['initial_sha256']:
        raise ValueError('Adapted t0 receipt mismatch')
    epoch=Time(origin['t0'],scale='utc')
    if method=='B1':
        model=core.physical_baseline(origin)
        builder=lambda log:model
    else:
        receipt=prior.read_json(source/'D_field.json')
        archive=raw/'direct_prepared.npz'
        v98.v96.verify(archive,receipt['prepared_sha256'])
        epochs=[date+f'T{hour:02d}:00:00' for hour in range(1,14)]
        with np.load(archive,allow_pickle=False) as data:
            model=FourCastDENDensity(epochs,data['lat'],data['lon'],data['rho_si']/1000.,data['zg'],
                source='Direct',height_source=HEIGHT_SOURCE,valid_columns=data['valid'],
                provenance=dict(prediction_SHA256=receipt['prediction_sha256'],future_reference_ZG_used=False))
        builder=lambda log:fields.AuditedProvider(model,log,1.)
    prior.dump(EX/f'{date}_{method}_once.json',dict(no_retry=True,initial_sha256=frozen['initial_sha256']))
    prior.RAW=local
    force,frame=prior.CommonForceModel(epoch,core.SPAN),prior.EarthFixedFrame(epoch)
    prior.run_arc(method,'full',prior.propagate,SETTINGS,epoch,initial,force,frame,
                  lambda name,log:builder(log),core.SPAN)
    prior.dump(EX/f'{date}_{method}_cost.json',dict(worker_wall_s=time.perf_counter()-started,
                                                   adaptation_wall_s=frozen['preparation_wall_s']))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('date',choices=tuple(DATES))
    parser.add_argument('stage',choices=('prepare','B1','D1'))
    args=parser.parse_args()
    prior.configure_time_data()
    local=RAW/args.date
    local.mkdir(exist_ok=True)
    try:
        if args.stage=='prepare':
            prepare(args.date,local)
        else:
            official(args.date,args.stage,local)
    except Exception:
        with (local/f'{args.stage}_failure.txt').open('x') as handle:
            handle.write(traceback.format_exc())
        raise
