"""Preflight and run one V100 frozen TIE-GCM density scenario."""
import argparse
from dataclasses import asdict
import json
import time
import traceback

from astropy.time import Time
import numpy as np

from atmosphere.density_interface import DensityQuery
from atmosphere.provisional_coordinate_adapter import A_WGS84, B_SPHERE, ProvisionalCoordinateAdapter
from atmosphere.tiegcm_frozen_snapshot import FrozenTiegcmSnapshot, trend_density
import run_swarm_3d_density_orbit_v100 as run

prior = run.prior
# Reject rather than clamp if the frozen local rate implies >100-fold change.
TREND_LIMIT = np.log(100.)


class Query:
    def __init__(self, epoch, adapter, recent, previous, log):
        self.epoch, self.adapter, self.recent, self.previous = epoch, adapter, recent, previous
        self.log = log
        self.durations = []

    def density_kg_m3(self, query):
        started = time.perf_counter()
        point = self.adapter.adapt(query)
        current = self.adapter.query_provisional(self.recent, query).native_result
        audit = dict(event='TIEGCM_density', coordinates=asdict(point), recent=current.metadata)
        value = current.rho_kg_m3
        reason = current.reason
        if current.valid and self.previous is not None:
            older = self.adapter.query_provisional(self.previous, query).native_result
            audit['previous'] = older.metadata
            reason = older.reason
            if older.valid:
                elapsed = max(0.,float((query.utc-self.epoch).sec))
                exponent = (np.log(value)-np.log(older.rho_kg_m3))*elapsed/600
                if abs(exponent)>TREND_LIMIT:
                    reason = 'TREND_AMPLIFICATION_LIMIT'
                else:
                    try:
                        value = trend_density(value,older.rho_kg_m3,elapsed)
                    except ValueError as error:
                        reason = str(error)
        if not reason and (value is None or not np.isfinite(value) or value <= 0):
            reason = 'INVALID_DENSITY'
        self.durations.append(time.perf_counter()-started)
        self.log(dict(audit, valid=not reason, reason=reason, rho_kg_m3=None if reason else value))
        if reason:
            raise ValueError(reason)
        return value


def load(label, index, utc):
    directory = run.ROOT/f'experiments/tiegcm2023_{label}_continuous_v1'
    path = directory/'secondary_012.nc'
    with (directory/'data_audit.json').open() as handle:
        record = next(row for row in json.load(handle)['files'] if row['file']==path.name)
    # Expected file hash is identity evidence from the original audit. Hash only
    # the loaded slices here, to avoid reading bytes from future model records.
    import hashlib
    field = FrozenTiegcmSnapshot(path,index,utc)
    receipt = dict(path=str(path.relative_to(run.ROOT)), record=index, time=utc,
                   historical_whole_file_sha256=record['sha256'],
                   slice_sha256={key:hashlib.sha256(value.astype('<f8').tobytes()).hexdigest()
                                 for key,value in field.cache.items()})
    return field, receipt


def snapshots(epoch, method):
    started = time.perf_counter()
    meta = prior.read_json(run.EX/'initial.json')
    initial = np.array(meta['initial'])
    if run.v98.digest(initial) != meta['initial_sha256']:
        raise ValueError('Frozen initial state altered')
    label = 's3' if method=='E' else 's7'
    frame, receipt = load(label,11,'2023-03-22T18:00:00')
    prev = None
    assets = [receipt]
    if method=='D':
        prev, receipt = load(label,10,'2023-03-22T17:50:00')
        assets.append(receipt)
    read_wall = time.perf_counter()-started
    adapter = ProvisionalCoordinateAdapter(assumption=B_SPHERE,sphere_radius_m=6371000) if method=='F' else (
        ProvisionalCoordinateAdapter(assumption=A_WGS84))
    prior.dump(run.EX/f'{method}_once.json',dict(no_retry=True, assets=assets, mapping=adapter.assumption,
        trend_limit_factor=100 if method=='D' else None, t0=run.T0,
        status='ENGINEERING_EXPLORATION / CONDITIONAL_HINDCAST / EXTERNAL_DATUM_UNVERIFIED'))
    ref = run.reference(epoch)
    reasons = {}
    valid_output = 0
    with (run.RAW/f'{method}_coverage.jsonl').open('x') as handle:
        model = Query(epoch,adapter,frame,prev,lambda row: handle.write(json.dumps(row,allow_nan=False)+'\n'))
        for i,(t,p) in enumerate(zip(ref.times,ref.positions_m)):
            try:
                model.density_kg_m3(DensityQuery.from_itrs(t,p))
                valid_output += (i % 6 == 0)
            except ValueError as error:
                reason = str(error)
                reasons[reason] = reasons.get(reason,0)+1
    coverage = dict(total_10s=len(ref.times), covered_10s=len(ref.times)-sum(reasons.values()),
                    total_60s=len(run.OUTPUT),covered_60s=valid_output,reasons=reasons,
                    snapshot_prepare_wall_s=read_wall)
    prior.dump(run.EX/f'{method}_coverage.json',coverage)
    print(method,coverage,flush=True)
    if reasons:
        return
    arc_model = None

    def factory(name,log):
        nonlocal arc_model
        arc_model = Query(epoch,adapter,frame,prev,log)
        return arc_model

    if method=='C':
        settings = prior.read_json(run.v98.v96.EX/'experiment_config.json')
        force, fixed = prior.CommonForceModel(epoch,120), prior.EarthFixedFrame(epoch)
        prior.RAW = run.RAW
        rk = prior.run_arc(method,'short_rk45',prior.propagate,settings['RK45'],epoch,initial,force,fixed,factory,120)
        dop = prior.run_arc(method,'short_dop853',prior.dop853_segment,settings['DOP853'],epoch,initial,force,fixed,factory,120)
        difference = float(np.max(np.linalg.norm(rk[:,:3]-dop[:,:3],axis=1)))
        prior.dump(run.EX/'numerical_check.json',dict(seconds=120,max_position_difference_m=difference,
            threshold_m=.02,passed=difference<=.02))
        if difference>.02:
            raise ValueError('Short-arc numerical discrepancy exceeds gate')
    try:
        run.integrate(method,epoch,initial,factory)
    except Exception:
        (run.RAW/f'{method}_failure.txt').write_text(traceback.format_exc())
        raise
    duration = arc_model.durations
    prior.dump(run.EX/f'{method}_performance.json',dict(all_density_queries=len(duration),
        query_mean_s=float(np.mean(duration)),query_p95_s=float(np.percentile(duration,95)),
        end_to_end_wall_s=time.perf_counter()-started))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('method', choices=tuple('CDEF'))
    args = parser.parse_args()
    prior.configure_time_data()
    snapshots(Time(run.T0,scale='utc'),args.method)
