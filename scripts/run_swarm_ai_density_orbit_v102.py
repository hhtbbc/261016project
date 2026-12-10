"""V102 common-TLE CPU propagation; start B independently of field preparation."""
import argparse
from dataclasses import asdict
import json
import time
import traceback

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_sgp4_rk45_comparison_v98 as v98
from run_swarm_3d_density_orbit_v100 import ConstantDrivers, OUTPUT, PROBES, SPAN
from atmosphere.msis_density_provider import FrozenGfzDrivers, MsisDrivers
from orbit.sgp4_baseline import parse_tle, propagate

ROOT, prior = v98.ROOT, v98.prior
TAG = 'swarm_ai_density_orbit_v102'
EX, RES, RAW = (ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
DAY, T0, END = '2023-03-24','2023-03-24T06:59:52','2023-03-24T12:59:52'
OLD_RAW = v98.RAW/DAY
CDF, SP3 = prior.CDF, prior.SP3
SETTINGS = v98.v96.EX/'experiment_config.json'
METHODS = tuple('ABCDE')


def reference(epoch):
    ref = prior.load_sp3_reference([SP3])
    head=ref.metadata['sources'][0]
    if (head['version'],head['frame'],head['native_time_system'],
            head['satellite_id'],head['epochs'])!=('d','IGS20','GPS','L47',8640):
        raise ValueError('SP3 identity mismatch')
    return ref.take_exact(epoch+TimeDelta(PROBES,format='sec'))


def prepare(epoch):
    for path in (SP3,SP3.with_suffix('.HDR'),prior.GFZ,prior.H6):
        v98.v96.verify(path,prior.APPROVED[path])
    for path,sha in prior.read_json(prior.H6)['implementation_sha256'].items():
        v98.v96.verify(ROOT/path,sha)
    ref=reference(epoch)
    old=prior.read_json(v98.EX/f'{DAY}_initial.json')
    tle_path=OLD_RAW/'selected.tle'
    v98.v96.verify(tle_path,old['tle_SHA256'])
    tle=parse_tle(*tle_path.read_text().splitlines())
    if (old['archive_id']!=342264 or tle.epoch.isot!='2023-03-24T04:15:18.177'
            or not tle.epoch<epoch or old['t0_utc']!=T0+'.000' or old['end_utc']!=END+'.000'):
        raise ValueError('V98 TLE or arc identity mismatch')
    initial=np.array(old['GCRS_si'])
    if v98.digest(initial)!=old['initial_SHA256']:
        raise ValueError('V98 initial hash mismatch')
    track=OLD_RAW/'full_A.npz'
    if track.is_file():
        measurement=prior.read_json(OLD_RAW/'full_A.json')
        v98.v96.verify(track,measurement['trajectory_SHA256'])
        mode='REUSED_V98'
    else:
        track=RAW/'full_A.npz'
        started=time.perf_counter()
        times=epoch+TimeDelta(OUTPUT,format='sec')
        p,v,_=propagate(tle,times)
        p,v=prior.transform_state(p,v,times,'TEME','GCRS')
        with track.open('xb') as handle:
            np.savez_compressed(handle,states=np.column_stack((p,v)),seconds=OUTPUT)
        measurement=dict(wall_s=time.perf_counter()-started,trajectory_SHA256=prior.sha(track))
        mode='REPRODUCED_FROZEN_TLE_ONCE'
    with np.load(track,allow_pickle=False) as data:
        np.testing.assert_array_equal(data['seconds'],OUTPUT)
        np.testing.assert_array_equal(data['states'][0],initial)
        if data['states'].shape!=(361,6) or not np.isfinite(data['states']).all():
            raise ValueError('Invalid SGP4 trajectory')
    v98_old_metrics=v98.RES/'orbit_horizon_metrics.csv'
    driver=FrozenGfzDrivers(prior.GFZ).at(epoch)
    prior.dump(EX/'common_initial.json',dict(t0=T0,end=END,initial=initial.tolist(),initial_sha256=v98.digest(initial),
        v98_initial_receipt_sha256=prior.sha(v98.EX/f'{DAY}_initial.json'),
        tle_archive_id=342264,tle_epoch=tle.epoch.isot,tle_sha256=old['tle_SHA256'],
        teme_initial=old['TEME_si'], driver=asdict(driver),driver_sha256=prior.sha(prior.GFZ),
        SP3_sha256=prior.sha(SP3),SP3_HDR_sha256=prior.sha(SP3.with_suffix('.HDR')),
        output_epochs=len(ref.times[::6]),A_mode=mode,A_path=str(track.relative_to(ROOT)),
        A_receipt=measurement,v98_orbit_metrics_sha256=prior.sha(v98_old_metrics),
        B_mode='NEW_FROZEN_ORIGIN_VECTOR_V98_ONLINE_DRIVER_UPDATED'))
    prior.dump(EX/'experiment_config.json',dict(window=[T0,END],duration_s=SPAN,output_s=60,
        methods=dict(A='SGP4/WGS72',B='NRLMSISE-00 frozen t0 GFZ',C='AUTHOR_TIEGCM_3D_PERSISTENCE at 06:00',
                     D='Direct saved 01–13 UTC',E='Direct with fixed pre-t0 calibration'),
        RK45=prior.read_json(SETTINGS)['RK45'],
        aero=dict(mass_kg=400,Cd=2.2,area_m2=1,wind='zero ITRS'),
        labels=['ENGINEERING_EXPLORATION','CONDITIONAL_HINDCAST','PROVISIONAL_COORDINATE_MAPPING',
                'EXTERNAL_DATUM_UNVERIFIED','SYNTHETIC_AERODYNAMIC_PARAMETERS','FORCE_MODEL_INCOMPLETE',
                'AVAILABILITY_UNVERIFIED','EXPOSED_HISTORICAL_DEVELOPMENT_WINDOW']))


class TimedProvider:
    def __init__(self,source):
        self.source=source
        self.elapsed=[]

    def density_kg_m3(self,query):
        tick=time.perf_counter()
        value=self.source.density_kg_m3(query)
        self.elapsed.append(time.perf_counter()-tick)
        if not np.isfinite(value) or value<=0:
            raise ValueError('Invalid density')
        return value


def run_arc(name,phase,epoch,initial,factory,span,solver=None,options=None):
    prior.RAW=RAW
    force,frame=prior.CommonForceModel(epoch,span),prior.EarthFixedFrame(epoch)
    return prior.run_arc(name,phase,solver or prior.propagate,options or prior.read_json(SETTINGS)['RK45'],
                         epoch,initial,force,frame,factory,span)


def physical_baseline(origin):
    return prior.Msise00Provider(ConstantDrivers(MsisDrivers(**origin['driver'])))


def run_method(epoch,method):
    started=time.perf_counter()
    origin=prior.read_json(EX/'common_initial.json')
    initial=np.array(origin['initial'])
    if v98.digest(initial)!=origin['initial_sha256']:
        raise ValueError('Shared initial state changed')
    prior.dump(EX/f'{method}_once.json',dict(t0=T0,no_retry=True))
    try:
        preparation={}
        if method=='B':
            model=physical_baseline(origin)
            builder=lambda log:model
        else:
            from prepare_swarm_ai_fields_v102 import worker_provider
            builder,preparation=worker_provider(method)
        elapsed=None
        def factory(name,log):
            nonlocal elapsed
            elapsed=TimedProvider(builder(log))
            return elapsed
        run_arc(method,'full',epoch,initial,factory,SPAN)
        arc=prior.read_json(RAW/f'full_{method}.json')
        durations=np.array(elapsed.elapsed)
        np.testing.assert_equal(len(durations),arc['nfev']+len(OUTPUT))
        prior.dump(EX/f'{method}_performance.json',dict(**preparation,actual_queries=len(durations),
             mean_s=float(durations.mean()),p95_s=float(np.percentile(durations,95)),
             end_to_end_wall_s=time.perf_counter()-started))
    except Exception:
        with (RAW/f'{method}_failure.txt').open('x') as handle:
            handle.write(traceback.format_exc())
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('prepare','B','C','D','E'))
    stage=parser.parse_args().stage
    prior.configure_time_data()
    epoch=Time(T0,scale='utc')
    if stage=='prepare':
        prepare(epoch)
    else:
        run_method(epoch,stage)
