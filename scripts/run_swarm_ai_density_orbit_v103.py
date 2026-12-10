"""Frozen January role and scoped bindings to the V102 calculation kernels."""
import argparse
from dataclasses import asdict
from pathlib import Path
import time

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_ai_density_orbit_v102 as core
from orbit.sgp4_baseline import parse_tle, propagate

ROOT, prior, v98 = core.ROOT, core.prior, core.v98
DAY = '2023-01-04'
T0, END = DAY+'T06:59:52', DAY+'T12:59:52'
TAG = 'swarm_ai_density_orbit_v103'
EX, RES, RAW = (ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
OLD_RAW = v98.RAW/DAY
SP3 = ROOT/'data/raw/swarm_coordinate_orbit_readiness_v1/extracted/SW_OPER_SP3ACOM_2__20230103T235942_20230104T235942_0203.sp3'
CDF = ROOT/'data/raw/fourcastden_swarm_observation_v1/extracted/SW_OPER_DNSAPOD_2__20230104T000000_20230104T235930_0301.cdf'
V91 = ROOT/'experiments/end_to_end_orbit_prediction_v91'
DRIVER = V91/'msis_driver_frozen.json'
EXPECTED = {SP3:'52e9b1d540c09511dc814bf8ad2957d71cef4a55f3c079f446533e683b48205e',
            SP3.with_suffix('.HDR'):'853d7a73e1a3c3026ff327597e972f49877f670277cbe79398caf6275e6ca5ed',
            CDF:'c816c8c57dc954c025a85257510d52c8c279104cdbda554ddad6779f38cd4049',
            DRIVER:'5b5619c12238dc55e3a62d5b5f6caf7aa88489ca15ea431187725f160caf4543'}
TLE_EPOCH = '2023-01-03T13:50:07.695'
AUTHOR_SHA = 'e35d81e33ac6391abcea57f7f6883ceabe3520011facbdab74e2916517ff2609'
DIRECT_SHA = '00ca470a2f7c2da2ccec28d413ed112e752da87bf97512cc0108aaa9228fa97a'


def bind():
    """Select V103 paths in this process while preserving historical script hashes."""
    core.TAG,core.DAY,core.T0,core.END = TAG,DAY,T0,END
    core.EX,core.RES,core.RAW,core.OLD_RAW = EX,RES,RAW,OLD_RAW
    core.SP3,core.CDF = SP3,CDF
    prior.APPROVED = {**prior.APPROVED,**EXPECTED}
    import prepare_swarm_ai_fields_v102 as fields
    fields.FOLDER,fields.ARRAYS,_ = fields.v91.oldpaths(DAY)
    fields.DIRECT=fields.ARRAYS/f'{DAY}_Direct.npz'
    fields.DIRECT_SHA,fields.AUTHOR_SHA = DIRECT_SHA,AUTHOR_SHA
    fields.EPOCHS=[f'{DAY}T{hour:02d}:00:00' for hour in range(1,14)]
    fields.AUTHOR_TIME=fields.EPOCHS[5]
    fields.day_file=lambda hour:fields.FOLDER/'data_view'/f'2023_01_04_{hour:02d}0000.npz'
    return fields


def prepare(epoch):
    for path,sha in EXPECTED.items():
        v98.v96.verify(path,sha)
    v98.v96.verify(prior.H6,prior.APPROVED[prior.H6])
    for name,sha in prior.read_json(prior.H6)['implementation_sha256'].items():
        v98.v96.verify(ROOT/name,sha)
    ref=core.reference(epoch)
    origin_path=v98.EX/f'{DAY}_initial.json'
    origin=prior.read_json(origin_path)
    archived=v98.RAW/'satchecker_jan.json'
    v98.v96.verify(archived,origin['archive_SHA256'])
    tle_path=OLD_RAW/'selected.tle'
    v98.v96.verify(tle_path,origin['tle_SHA256'])
    tle=parse_tle(*tle_path.read_text().splitlines())
    if (tle.epoch.isot!=TLE_EPOCH or not tle.epoch<epoch or origin['t0_utc']!=T0+'.000'
            or origin['end_utc']!=END+'.000'):
        raise ValueError('Incorrect TLE or frozen interval')
    initial=np.array(origin['GCRS_si'])
    if v98.digest(initial)!=origin['initial_SHA256']:
        raise ValueError('V98 shared initial hash mismatch')
    track=OLD_RAW/'full_A.npz'
    if track.is_file():
        measurement=prior.read_json(track.with_suffix('.json'))
        v98.v96.verify(track,measurement['trajectory_SHA256'])
        mode='REUSED_V98'
    else:
        track=RAW/'full_A.npz'
        started=time.perf_counter()
        times=epoch+TimeDelta(core.OUTPUT,format='sec')
        p,v,_=propagate(tle,times)
        p,v=prior.transform_state(p,v,times,'TEME','GCRS')
        with track.open('xb') as handle:
            np.savez_compressed(handle,states=np.column_stack((p,v)),seconds=core.OUTPUT)
        measurement=dict(wall_s=time.perf_counter()-started,trajectory_SHA256=prior.sha(track))
        mode='REPRODUCED_FROZEN_TLE_ONCE'
    with np.load(track,allow_pickle=False) as data:
        np.testing.assert_array_equal(data['seconds'],core.OUTPUT)
        np.testing.assert_array_equal(data['states'][0],initial)
        if data['states'].shape!=(361,6) or not np.isfinite(data['states']).all():
            raise ValueError('Invalid SGP4 trajectory')
    driver=core.FrozenGfzDrivers(DRIVER).at(epoch)
    prior.dump(EX/'common_initial.json',dict(t0=T0,end=END,initial=initial.tolist(),
        initial_sha256=origin['initial_SHA256'],v98_initial_receipt_sha256=prior.sha(origin_path),
        tle_epoch=TLE_EPOCH,tle_source=origin['archive'],tle_sha256=origin['tle_SHA256'],
        tle_release='TLE_AVAILABILITY_UNVERIFIED',teme_initial=origin['TEME_si'],
        driver=asdict(driver),driver_path=str(DRIVER.relative_to(ROOT)),driver_sha256=EXPECTED[DRIVER],
        SP3_sha256=EXPECTED[SP3],SP3_HDR_sha256=EXPECTED[SP3.with_suffix('.HDR')],
        output_epochs=len(ref.times[::6]),A_mode=mode,A_path=str(track.relative_to(ROOT)),
        A_receipt=measurement,v98_orbit_metrics_sha256=prior.sha(v98.RES/'orbit_horizon_metrics.csv'),
        B_mode='NEW_FROZEN_ORIGIN_VECTOR_V98_ONLINE_DRIVER_UPDATED'))
    config=prior.read_json(ROOT/'experiments/swarm_ai_density_orbit_v102/experiment_config.json')
    config['window']=[T0,END]
    config['replication_of']='V102; Jan4 inputs; same methods, numerics and masks'
    prior.dump(EX/'experiment_config.json',config)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('prepare','B','C','D','E'))
    stage=parser.parse_args().stage
    bind()
    prior.configure_time_data()
    epoch=Time(T0,scale='utc')
    if stage=='prepare':
        prepare(epoch)
    else:
        core.run_method(epoch,stage)
