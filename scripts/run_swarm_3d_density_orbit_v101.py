"""One-shot V101 reproduction of the V100 A/B/C calculation."""
import argparse
from dataclasses import asdict
import hashlib
import json
import resource
import time
import traceback

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_3d_density_orbit_v100 as v100
from run_swarm_3d_density_snapshot_v100 import Query
from atmosphere.density_interface import DensityQuery
from atmosphere.msis_density_provider import FrozenGfzDrivers, MsisDrivers
from atmosphere.provisional_coordinate_adapter import A_WGS84, ProvisionalCoordinateAdapter
from atmosphere.tiegcm_frozen_snapshot import FrozenTiegcmSnapshot
from orbit.sgp4_baseline import propagate, read_archive

ROOT, prior, v98 = v100.ROOT, v100.prior, v100.v98
ConstantDrivers = v100.ConstantDrivers
TAG = 'swarm_3d_density_orbit_v101'
EX, RES, RAW = (ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
T0, SNAPSHOT = '2023-03-21T06:59:52', '2023-03-21T06:50:00'
SPAN, OUTPUT, PROBES = v100.SPAN, v100.OUTPUT, v100.PROBES
SP3 = ROOT/'data/raw/orbits/swarm_a/extracted/SW_OPER_SP3ACOM_2__20230320T235942_20230321T235942_0203.sp3'
TLE = ROOT/'data/raw/meeting_sources/swarm_A_tle_202303.txt'
CROSS = ROOT/'data/raw/orbits/tle/swarm_a_20230320_23_eth_archive.json'
NC = ROOT/'experiments/tiegcm2023_s7_continuous_v1/secondary_003.nc'
EXPECTED = {
    SP3:'006b0a3dbb7b6e78170f8a5710ca98c3ba61befe6744cc67b5db44628ecff3d2',
    TLE:'949e648fd56806b6e6abd20d892e74822fccefc9cacc75023195237ef3fecbc1',
    NC:'940614d132ab31960aeb83cb47f152743c48237d3d90068df1abf380ed595acd',
    prior.GFZ:prior.APPROVED[prior.GFZ], prior.H6:prior.APPROVED[prior.H6]}
SETTINGS = v98.v96.EX/'experiment_config.json'


def reference(epoch):
    series = prior.load_sp3_reference([SP3])
    meta = series.metadata['sources'][0]
    if len(series.times)!=8640 or (series.frame,meta['version'],meta['satellite_id'])!=('IGS20','d','L47'):
        raise ValueError('SP3 header contract mismatch')
    return series.take_exact(epoch+TimeDelta(PROBES,format='sec'))


def snapshot():
    field = FrozenTiegcmSnapshot(NC,16,SNAPSHOT)
    identity = {key:hashlib.sha256(value.astype('<f8').tobytes()).hexdigest()
                for key,value in field.cache.items()}
    return field, identity


def prepare(epoch):
    for path,sha in EXPECTED.items():
        v98.v96.verify(path,sha)
    for path,sha in prior.read_json(prior.H6)['implementation_sha256'].items():
        v98.v96.verify(ROOT/path,sha)
    tle = v98.select_tle(read_archive(TLE),epoch)
    other = v98.select_tle(read_archive(CROSS),epoch)
    if (tle.epoch.isot!='2023-03-21T05:52:59.489'
            or (tle.archive_id,tle.line1,tle.line2)!=(other.archive_id,other.line1,other.line2)):
        raise ValueError('Frozen TLE epoch or cross-receipt mismatch')
    drivers = FrozenGfzDrivers(prior.GFZ).at(epoch)
    ref = reference(epoch)
    started = time.perf_counter()
    field, identity = snapshot()
    prepare_wall = time.perf_counter()-started
    adapter = ProvisionalCoordinateAdapter(assumption=A_WGS84)
    reasons, valid_60 = {}, 0
    with (RAW/'coverage.jsonl').open('x') as handle:
        model = Query(epoch,adapter,field,None,lambda row:handle.write(json.dumps(row,allow_nan=False)+'\n'))
        for index,(t,p) in enumerate(zip(ref.times,ref.positions_m)):
            try:
                model.density_kg_m3(DensityQuery.from_itrs(t,p))
                valid_60 += index%6==0
            except ValueError as error:
                reason=str(error)
                reasons[reason]=reasons.get(reason,0)+1
    prior.dump(EX/'C_coverage.json',dict(total_10s=len(ref.times),covered_10s=len(ref.times)-sum(reasons.values()),
        total_60s=len(OUTPUT),covered_60s=valid_60,reasons=reasons,snapshot_prepare_wall_s=prepare_wall))
    prior.dump(EX/'asset_receipt.json',dict(files={str(p.relative_to(ROOT)):s for p,s in EXPECTED.items()},
        cross_archive_sha256=prior.sha(CROSS),SP3_HDR_sha256=prior.sha(SP3.with_suffix('.HDR')),
        snapshots=[dict(record=16,utc=SNAPSHOT,sha256_normalized_slices=identity)],
        snapshot_age_start_s=round((epoch-Time(SNAPSHOT,scale='utc')).sec,6),
        snapshot_age_end_s=round((epoch-Time(SNAPSHOT,scale='utc')).sec+SPAN,6),
        tle_age_s=(epoch-tle.epoch).sec, tle_release='TLE_AVAILABILITY_UNVERIFIED'))
    times = epoch+TimeDelta(OUTPUT,format='sec')
    prior.dump(EX/'A_once.json',dict(no_retry=True,t0=T0))
    with (RAW/'selected.tle').open('x') as handle:
        handle.write(tle.line1+'\n'+tle.line2+'\n')
    started = time.perf_counter()
    p,v,_ = propagate(tle,times)
    core = time.perf_counter()-started
    g,w = prior.transform_state(p,v,times,'TEME','GCRS')
    wall = time.perf_counter()-started
    states=np.column_stack((g,w))
    with (RAW/'full_A.npz').open('xb') as handle:
        np.savez_compressed(handle,states=states,seconds=OUTPUT)
    prior.dump(EX/'initial.json',dict(t0_utc=epoch.isot,end_utc=times[-1].isot,
        initial=states[0].tolist(),TEME_si=np.r_[p[0],v[0]].tolist(),initial_sha256=v98.digest(states[0]),
        tle_epoch=tle.epoch.isot,tle_archive_id=tle.archive_id,tle_sha256=prior.sha(RAW/'selected.tle'),
        driver=asdict(drivers),A_core_s=core,A_wall_s=wall,A_track_sha256=prior.sha(RAW/'full_A.npz'),
        A_peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    if reasons:
        raise ValueError(f'C preflight rejected, {reasons}')
    settings = prior.read_json(SETTINGS)
    prior.RAW=RAW
    force, fixed = prior.CommonForceModel(epoch,120), prior.EarthFixedFrame(epoch)
    factory=lambda name,log:Query(epoch,adapter,field,None,log)
    rk = prior.run_arc('C','short_rk45',prior.propagate,settings['RK45'],epoch,states[0],force,fixed,factory,120)
    dop = prior.run_arc('C','short_dop853',prior.dop853_segment,settings['DOP853'],epoch,states[0],force,fixed,factory,120)
    difference=float(np.max(np.linalg.norm(rk[:,:3]-dop[:,:3],axis=1)))
    prior.dump(EX/'numerical_check.json',dict(span_s=120,max_difference_m=difference,gate_m=.02,passed=difference<=.02))
    if difference>.02:
        raise ValueError('Short-arc numerical discrepancy')


def integrate(epoch,method):
    started=time.perf_counter()
    initial = prior.read_json(EX/'initial.json')
    frozen = prior.read_json(EX/'asset_receipt.json')
    state = np.array(initial['initial'])
    if v98.digest(state)!=initial['initial_sha256']:
        raise ValueError('Frozen initial state altered')
    if not prior.read_json(EX/'numerical_check.json')['passed']:
        raise ValueError('Numerical gate failed')
    model = None
    read_wall = None
    def factory(name,log):
        nonlocal model
        if name=='B':
            model=prior.Msise00Provider(v100.ConstantDrivers(MsisDrivers(**initial['driver'])))
        else:
            model=Query(epoch,ProvisionalCoordinateAdapter(assumption=A_WGS84),field,None,log)
        return model
    if method=='C':
        field, identity=snapshot()
        if identity!=frozen['snapshots'][0]['sha256_normalized_slices']:
            raise ValueError('Snapshot changed after preregistration')
        read_wall=time.perf_counter()-started
    prior.dump(EX/f'{method}_once.json',dict(no_retry=True,t0=T0))
    prior.RAW=RAW
    force,fixed=prior.CommonForceModel(epoch,SPAN),prior.EarthFixedFrame(epoch)
    try:
        prior.run_arc(method,'full',prior.propagate,prior.read_json(SETTINGS)['RK45'],
                      epoch,state,force,fixed,factory,SPAN)
    except Exception:
        with (RAW/f'{method}_failure.txt').open('x') as handle:
            handle.write(traceback.format_exc())
        raise
    elapsed=model.durations if method=='C' else []
    prior.dump(EX/f'{method}_performance.json',dict(end_to_end_wall_s=time.perf_counter()-started,
        snapshot_prepare_wall_s=read_wall,query_mean_s=float(np.mean(elapsed)) if elapsed else None,
        query_p95_s=float(np.percentile(elapsed,95)) if elapsed else None))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('prepare','B','C'))
    args=parser.parse_args()
    prior.configure_time_data()
    epoch=Time(T0,scale='utc')
    if args.stage=='prepare':
        prepare(epoch)
    else:
        integrate(epoch,args.stage)
