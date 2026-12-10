"""V100 common-state propagation. SP3 is used only for coverage and scoring."""
import argparse
from dataclasses import asdict
from pathlib import Path
import time

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_sgp4_rk45_comparison_v98 as v98
from atmosphere.msis_density_provider import FrozenGfzDrivers
from orbit.sgp4_baseline import propagate, read_archive

ROOT, prior = v98.ROOT, v98.prior
TAG = 'swarm_3d_density_orbit_v100'
EX, RES, RAW = (ROOT / folder / TAG for folder in ('experiments', 'results', 'data/raw'))
T0 = '2023-03-22T18:00:02'
SPAN = 21600
OUTPUT = np.arange(0, SPAN + 1, 60)
PROBES = np.arange(0, SPAN + 1, 10)


def reference(epoch):
    paths = sorted((ROOT/'data/raw/orbits/swarm_a/extracted').glob('*.sp3'))[1:]
    expected = ('20230322T235942_0203.sp3', '20230323T235942_0203.sp3')
    if len(paths) != 2 or not all(p.name.endswith(s) for p,s in zip(paths, expected)):
        raise ValueError('Missing exact SP3 coverage assets')
    return prior.load_sp3_reference(paths).take_exact(epoch + TimeDelta(PROBES, format='sec'))


def integrate(method, epoch, initial, provider):
    prior.RAW = RAW
    options = prior.read_json(v98.v96.EX/'experiment_config.json')['RK45']
    force, frame = prior.CommonForceModel(epoch, SPAN), prior.EarthFixedFrame(epoch)
    print('BEGIN', method, flush=True)
    return prior.run_arc(method, 'full', prior.propagate, options, epoch, initial, force, frame,
                         provider, SPAN)


class ConstantDrivers:
    def __init__(self, drivers):
        self.drivers = drivers

    def at(self, utc):
        return self.drivers


def baseline(epoch):
    archive = v98.RAW/'eth_2023-03-24.json'
    cross = v98.RAW/'satchecker_mar.json'
    records = read_archive(archive)
    selected = v98.select_tle(records, epoch)
    match = [item for item in prior.read_json(cross)['data']
             if item['tle_line1'][18:32] == selected.line1[18:32]]
    if len(match) != 1 or match[0]['tle_line2'] != selected.line2 or (
        match[0]['tle_line1'][:68].replace('00000-0','00000+0') != selected.line1[:68]):
        raise ValueError('TLE archive cross-check failed')
    times = epoch + TimeDelta(OUTPUT, format='sec')
    ref = reference(epoch)
    v98.v96.verify(prior.H6, prior.APPROVED[prior.H6])
    v98.v96.verify(prior.GFZ, prior.APPROVED[prior.GFZ])
    for rel, sha in prior.read_json(prior.H6)['implementation_sha256'].items():
        v98.v96.verify(ROOT/rel, sha)
    drivers = FrozenGfzDrivers(prior.GFZ).at(epoch)
    prior.dump(EX/'baseline_once.json', dict(no_retry=True, t0=T0))
    with (RAW/'selected.tle').open('x') as handle:
        handle.write(selected.line1+'\n'+selected.line2+'\n')
    started = time.perf_counter()
    p,v,_ = propagate(selected,times)
    sgp4 = time.perf_counter()-started
    pi,vi = prior.transform_state(p,v,times,'TEME','GCRS')
    wall = time.perf_counter()-started
    states = np.column_stack((pi,vi))
    initial = states[0].copy()
    with (RAW/'full_A.npz').open('xb') as handle:
        np.savez_compressed(handle, states=states, seconds=OUTPUT)
    prior.dump(EX/'initial.json', dict(t0_utc=epoch.isot,end_utc=times[-1].isot,
        tle_epoch=selected.epoch.isot, tle_archive_id=selected.archive_id,
        tle_sha256=prior.sha(RAW/'selected.tle'), archive_sha256=prior.sha(archive),
        cross_archive_sha256=prior.sha(cross), TEME_si=np.r_[p[0],v[0]].tolist(),
        initial=initial.tolist(), initial_sha256=v98.digest(initial),
        references=[dict(source,path=str(Path(source['path']).relative_to(ROOT)))
                    for source in ref.metadata['sources']], probe_count=len(ref.times),
        driver=asdict(drivers), driver_sha256=prior.sha(prior.GFZ),
        availability='AVAILABILITY_UNVERIFIED', A_wall_s=wall, A_core_s=sgp4,
        A_track_sha256=prior.sha(RAW/'full_A.npz')))
    msis = prior.Msise00Provider(ConstantDrivers(drivers))
    integrate('B',epoch,initial,lambda name, log: msis)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('baseline',))
    args = parser.parse_args()
    prior.configure_time_data()
    epoch = Time(T0,scale='utc')
    baseline(epoch)
