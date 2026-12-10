"""Single-use V95 Swarm-A replay vs NRLMSISE-00; conditionally referenced hindcast."""
import csv
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import resource
import time
import traceback

import astropy.units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time, TimeDelta
import cdflib
import numpy as np
import pymsis

from atmosphere.msis_density_provider import FrozenGfzDrivers, MsisDensityProvider
from atmosphere.swarm_observed_density_replay import AlongTrackDensityReplay
from evaluation.orbit_data import load_sp3_reference
from evaluation.orbit_interpolation import HermiteOrbit
from evaluation.swarm_density_comparison import quality_mask
from orbit.common_force_model import CommonForceModel
from orbit.dop853_events import dop853_segment
from orbit.drag import DragForce,DragProperties,EarthFixedFrame
from orbit.frames import configure_time_data,transform_state
from orbit.rk45_propagator import propagate

ROOT=Path(__file__).resolve().parents[1]
TAG='swarm_density_orbit_replay_v95'
EX,RES,RAW=(ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
V92=ROOT/'experiments/end_to_end_orbit_prediction_v92'
EPOCH='2023-03-24T06:59:52'
METHODS=('E0','E1','E1R','E3')
LABELS=['ALONG_TRACK_OBSERVATION_REPLAY','HINDCAST','PROVISIONAL','SYNTHETIC_AERODYNAMIC_PARAMETERS',
        'FORCE_MODEL_INCOMPLETE','PROVISIONAL_EPHEMERIS']
CDF=ROOT/'data/raw/fourcastden_swarm_observation_v1/extracted/SW_OPER_DNSAPOD_2__20230324T000000_20230324T235930_0301.cdf'
SP3=ROOT/'data/raw/swarm_coordinate_orbit_readiness_v1/extracted/SW_OPER_SP3ACOM_2__20230323T235942_20230324T235942_0203.sp3'
GFZ=ROOT/'configs/nrlmsis2023_gfz_frozen.json'
H6=ROOT/'configs/provisional_common_force_model.json'
APPROVED={
    CDF:'0cd8b0487fec7108b9f17947141db8416e2ddcd46ea5f975d712aceff74f3244',
    SP3:'d9dbb515ea99c2ec5db9ea8989e8b4c263790b049e923c47804edccc9ed54a83',
    SP3.with_suffix('.HDR'):'a93a8aa5ae0b4de71af88bba9c71a1bc681209786ea23ad13719f7d078d593e0',
    GFZ:'66b9242f9e2f356f134c4152b839e2b46b0e72f9860a44872b9e138ef8ba56c4',
    H6:'4c8c1a5b85bfc50b8cc8ced8f85e55154fda696a495c5972ecb08241854778f8',
}


class Msise00Provider(MsisDensityProvider):
    """Reuse explicit GFZ/SI/query handling; select pymsis's separate MSISE-00 backend."""
    def __init__(self, drivers):
        super().__init__(drivers,version='2.1')
        self.version='0'

    def query_batch(self,*args,**kwargs):
        return [replace(result,model=f'NRLMSISE-00 / pymsis {pymsis.__version__}')
                for result in super().query_batch(*args,**kwargs)]


def read_json(path):
    return json.loads(path.read_text())


def dump(path,value):
    with path.open('x') as f:
        json.dump(value,f,indent=2,allow_nan=False)
        f.write('\n')


def table(path,rows):
    with path.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1048576),b''):
            h.update(chunk)
    return h.hexdigest()


def inputs():
    config=read_json(H6)
    frozen={**APPROVED,**{ROOT/key:value for key,value in config['implementation_sha256'].items()}}
    frozen.update({ROOT/item['path']:item['sha256'] for item in read_json(GFZ)['sources']})
    frozen.update({ROOT/'scripts/run_swarm_density_orbit_replay_v95.py':None,
                   ROOT/'src/atmosphere/swarm_observed_density_replay.py':None,
                   ROOT/'src/atmosphere/msis_density_provider.py':None})
    rows=[]
    for path,expected in frozen.items():
        path.resolve().relative_to(ROOT)
        actual=sha(path)
        if expected and actual!=expected:
            raise ValueError(f'Identity mismatch: {path.name}')
        rows.append(dict(path=str(path.relative_to(ROOT)),sha256=actual,expected_sha256=expected))
    table(EX/'source_asset_manifest.csv',rows)
    return config


def observations(epoch):
    start=np.datetime64('2023-03-24T06:59:30')
    stop=np.datetime64('2023-03-24T13:00:00')
    with cdflib.CDF(CDF) as cdf:
        utc=cdflib.cdfepoch.to_datetime(cdf.varget('time'))
        if cdf.varattsget('density')['UNITS']!='kg/m3':
            raise ValueError('DNSAPOD density unit mismatch')
        a,b=np.searchsorted(utc,[start,stop])
        columns={key:cdf.varget(key,startrec=int(a),endrec=int(b)) for key in
                 ('density','validity_flag','longitude','latitude','altitude')}
    t=Time(utc[a:b+1],scale='utc')
    if t[0].isot!='2023-03-24T06:59:30.000' or t[-1].isot!='2023-03-24T13:00:00.000':
        raise ValueError('Replay endpoint support is missing')
    obs=columns['density']
    valid,flags=quality_mask(obs,columns['validity_flag'])
    lon,lat,height=(columns[k] for k in ('longitude','latitude','altitude'))
    valid &= np.isfinite(lon)&np.isfinite(lat)&np.isfinite(height)&(abs(lat)<=90)
    loc=EarthLocation.from_geodetic(lon*u.deg,lat*u.deg,height*u.m,ellipsoid='GRS80')
    xyz=np.column_stack([x.to_value(u.m) for x in loc.geocentric])
    lon_wgs,lat_wgs,z_wgs=loc.to_geodetic('WGS84')
    driver=Msise00Provider(FrozenGfzDrivers(GFZ))
    model=np.full(len(obs),np.nan)
    result=driver.query_batch(t[valid],lon_wgs.deg[valid],lat_wgs.deg[valid],z_wgs.to_value(u.m)[valid])
    model[valid]=[r.rho_kg_m3 for r in result]
    quality=dict(records=len(t),nominal_flags=int((columns['validity_flag']==0).sum()),
        valid_samples=int(valid.sum()),invalid_density=int(flags['invalid_density'].sum()),
        anomalous_flags=int(flags['anomalous'].sum()),unknown_flags=int(flags['unknown'].sum()),
        first_UTC=t[0].isot,last_UTC=t[-1].isot,quantity='kg/m3')
    return driver,t,xyz,obs,model,valid,np.arange(a,b+1),quality


def run_arc(name,phase,solver,options,epoch,initial,force,frame,replay,span):
    output=np.arange(0,span+1,60)
    prefix=RAW/f'{phase}_{name}'
    query_path=prefix.with_suffix('.jsonl')
    started=time.perf_counter()
    queries=0
    with query_path.open('x',buffering=1024*1024) as journal:
        def log(row):
            journal.write(json.dumps(row,allow_nan=False)+'\n')

        density=replay(name,log) if name!='E0' else None
        drag=DragForce(frame,density,DragProperties(400.,1.,2.2,'V92 synthetic aero')) if density else None

        def rhs(seconds,state):
            nonlocal queries
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>=4*1024**2:
                raise RuntimeError('RSS budget exceeded')
            acceleration=force(seconds,state[:3],state[3:])
            if drag is not None:
                detail=drag.evaluate(seconds,state[:3],state[3:])
                drag_acceleration=detail['acceleration_gcrs_m_s2']
                acceleration=acceleration+drag_acceleration
                log(dict(event='RHS_drag',seconds=seconds,density_kg_m3=detail['density_kg_m3'],
                    position_itrs_m=detail['query'].position_itrs_m.tolist(),
                    relative_velocity_itrs_m_s=detail['relative_velocity_itrs_m_s'].tolist(),
                    acceleration_gcrs_m_s2=drag_acceleration.tolist()))
                queries+=1
            return np.r_[state[3:],acceleration]

        result=solver(rhs,initial[:3],initial[3:],(0.,float(span)),output,**options)
        np.testing.assert_array_equal(result.states[0],initial)
        samples=[]
        if drag is not None:
            for seconds,state in zip(output,result.states):
                detail=drag.evaluate(seconds,state[:3],state[3:])
                samples.append([seconds,detail['density_kg_m3'],np.linalg.norm(detail['acceleration_gcrs_m_s2']),
                                np.linalg.norm(detail['relative_velocity_itrs_m_s'])])
    with prefix.with_suffix('.npz').open('xb') as handle:
        np.savez_compressed(handle,states=result.states,seconds=output,internal=result.internal_times_s,drag=samples)
    receipt=dict(method=name,phase=phase,wall_s=time.perf_counter()-started,
        successful_rhs_density_queries=queries,accepted_steps=result.statistics['accepted_steps'],
        nfev=result.statistics['nfev'],peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        trajectory_SHA256=sha(prefix.with_suffix('.npz')),query_log_SHA256=sha(query_path))
    dump(prefix.with_suffix('.json'),receipt)
    print('PASS',phase,name,receipt,flush=True)
    return result.states


def main():
    started=time.perf_counter()
    for path in (EX,RES,RAW):
        if path.resolve()!=path or not path.is_dir():
            raise ValueError('Fresh project-local outputs required')
    dump(EX/'execution_once.json',dict(no_retry=True,methods=METHODS))
    stage='asset verification'
    try:
        configure_time_data()
        config=inputs()
        options=config['numerics_tight']
        if options!=read_json(V92/'experiment_config.json')['tight']:
            raise ValueError('Tight options differ from V92')
        ref=load_sp3_reference([SP3])
        epoch=Time(EPOCH,scale='utc')
        native=ref.take_exact(Time([epoch]))
        position,velocity=transform_state(native.positions_m,native.velocities_m_s,native.times,'ITRS','GCRS')
        initial=np.r_[position[0],velocity[0]]
        initial_sha=hashlib.sha256(initial.astype('<f8').tobytes()).hexdigest()
        if initial_sha!=read_json(V92/'common_initial_state_receipt.json')['initial_vector_SHA256']:
            raise ValueError('Initial state differs from V92')
        dump(EX/'common_initial_state_receipt.json',dict(epoch=EPOCH,GCRS=initial.tolist(),sha256=initial_sha))
        stage='density and reference support'
        msis,t,xyz,obs,model,valid,ids,quality=observations(epoch)

        def replay(name,log):
            if name=='E1':
                return msis
            return AlongTrackDensityReplay(epoch,t,model if name=='E1R' else obs,valid,ids,log)

        spans=(21600,10800,3600)
        span=None
        for candidate in spans:
            try:
                for name in ('E1R','E3'):
                    replay(name,None).validate_span(0,candidate)
            except ValueError:
                continue
            span=candidate
            break
        if span is None:
            raise ValueError('No continuous common replay window')
        ref.take_exact(epoch+TimeDelta(np.arange(0,span+1,60),format='sec'))
        # This postprocessed SP3 comparison is an audit only, never an input to MSIS or drag.
        hermite=HermiteOrbit(ref).evaluate(t)
        distance=np.linalg.norm(hermite.positions_m-xyz,axis=1)
        quality.update(SP3_DNSAPOD_coincidence_m=dict(RMS=float(np.sqrt(np.mean(distance**2))),
            P95=float(np.percentile(distance,95)),maximum=float(max(distance))),
            pre_and_post_support_only=['06:59:30','13:00:00'],main_07_to_125930=int(valid[1:-1].sum()))
        dump(EX/'data_quality.json',quality)
        dop=dict(rtol=2.5e-13,atol=[1e-6]*3+[1e-9]*3,max_step=15.)
        dump(EX/'experiment_config.json',dict(labels=LABELS,methods=METHODS,epoch=EPOCH,span_s=span,
            output_step_s=60,msis_backend='pymsis version=0 (NRLMSISE-00)',pymsis=pymsis.__version__,
            interpolation='linear; adjacent valid original 30 s nodes only',rk45=options,DOP853=dop,
            preflight=dict(seconds=600,max_state_difference_m=.02,max_pair_fraction=.01),
            aero=dict(mass_kg=400,Cd=2.2,area_m2=1,wind='zero ITRS'),SGP4='NOT_AVAILABLE'))
        with (RAW/'density_nodes.npz').open('xb') as f:
            np.savez_compressed(f,utc=t.isot,seconds=(t-epoch).sec,obs=obs,msise00=model,valid=valid,ids=ids,
                                position_itrs_m=xyz,sp3_separation_m=distance)
        force,frame=CommonForceModel(epoch,span),EarthFixedFrame(epoch)
        stage='600 s numerical preflight'
        rk,high={},{}
        for name in METHODS:
            rk[name]=run_arc(name,'short_rk45',propagate,options,epoch,initial,force,frame,replay,600)
            high[name]=run_arc(name,'short_dop853',dop853_segment,dop,epoch,initial,force,frame,replay,600)
        maximum=lambda a:float(np.linalg.norm(a[:,:3],axis=1).max())
        single={k:maximum(rk[k]-high[k]) for k in METHODS}
        pair={}
        from itertools import combinations
        for a,b in combinations(METHODS,2):
            response=maximum(high[a]-high[b])
            difference=maximum((rk[a]-rk[b])-(high[a]-high[b]))
            pair[f'{a}-{b}']=dict(response_m=response,difference_m=difference,pass_gate=difference<=.01*response)
        passed=max(single.values())<=.02 and all(v['pass_gate'] for v in pair.values())
        dump(EX/'numerical_validation.json',dict(passed=passed,single_max_difference_m=single,pairs=pair))
        if not passed:
            raise RuntimeError('Frozen short-arc numerical gate failed')
        stage='full propagation'
        for name in METHODS:
            run_arc(name,'full',propagate,options,epoch,initial,force,frame,replay,span)
        dump(EX/'run_summary.json',dict(completed=list(METHODS),duration_s=span,
            wall_s=time.perf_counter()-started,peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    except BaseException:
        dump(EX/'failure.json',dict(stage=stage,traceback=traceback.format_exc(),no_retry=True))
        raise


if __name__=='__main__':
    main()
