"""Prepare immutable author and AI query fields and the past-only multiplier."""
import argparse
import cProfile
import json
import time

from astropy.time import Time
import cdflib
import numpy as np

import run_swarm_ai_density_orbit_v102 as run
import run_end_to_end_orbit_v91 as v91
from run_real_development_v57 import bounded_density
from atmosphere.causal_density_correction import LogMedianCorrection
from atmosphere.density_interface import DensityQuery
from atmosphere.fourcastden_density import FourCastDENDensity, HEIGHT_SOURCE
from atmosphere.provisional_coordinate_adapter import A_WGS84, ProvisionalCoordinateAdapter
from atmosphere.tiegcm_frozen_snapshot import FrozenTiegcmSnapshot
from evaluation.swarm_density_comparison import paired_valid_mask

prior = run.prior
FOLDER, ARRAYS, _ = v91.oldpaths(run.DAY)
DIRECT = ARRAYS/f'{run.DAY}_Direct.npz'
DIRECT_SHA = '6c3965aec8f4b2806c51da33d69909d823204f477e7e0d47c824bb6f55a31efc'
AUTHOR_SHA = 'e37369be8b32df6aaeeb57102f80e507e6cc330b6e03c991379cff8c2822a125'
EPOCHS = [f'{run.DAY}T{hour:02d}:00:00' for hour in range(1,14)]
AUTHOR_TIME = EPOCHS[5]
V92 = run.ROOT/'experiments/end_to_end_orbit_prediction_v92'


class AuthorSnapshot(FrozenTiegcmSnapshot):
    """NPZ adapter for the V100 single-snapshot spatial interpolation kernel."""
    def __init__(self, lat, lon, den, zg):
        self.lat,self.lon=lat,lon
        self.epoch,self.record,self.source=Time(AUTHOR_TIME,scale='utc'),0,'author_0600'
        self.closed=False
        if den.shape!=(29,len(lat),len(lon)) or den.shape!=zg.shape:
            raise ValueError('Unexpected author interface grid shape')
        if (not np.isfinite(den).all() or not np.isfinite(zg).all()
                or not (den>0).all() or not (np.diff(zg,axis=0)>0).all()
                or not (np.diff(lat)>0).all() or not (np.diff(lon)>0).all()
                or not np.allclose(np.diff(np.r_[lon,lon[0]+360]),np.diff(lon)[0])):
            raise ValueError('Invalid author DEN/ZG')
        self.cache=dict(DEN=den*1000.,ZG=zg*.01)
        for item in (self.lat,self.lon,*self.cache.values()):
            item.flags.writeable=False


class AuditedProvider:
    def __init__(self,field,log,scale):
        self.field,self.log,self.scale=field,log,scale
        self.adapter=ProvisionalCoordinateAdapter(assumption=A_WGS84)

    def density_kg_m3(self,q):
        result=self.adapter.query_provisional(self.field,q)
        native=result.native_result
        rho=native.rho_kg_m3*self.scale if native.valid else None
        valid=rho is not None and np.isfinite(rho) and rho>0
        explanation=native.reason if not native.valid else ('' if valid else 'INVALID_SCALED_DENSITY')
        self.log(dict(event='V102_density',utc=q.utc.isot,position_itrs_m=q.position_itrs_m.tolist(),
             assumed_lat=result.coordinates.model_latitude_deg,assumed_lon=result.coordinates.model_longitude_deg,
             assumed_zg_m=result.coordinates.model_zg_m,valid=bool(valid),reason=explanation,
             rho_kg_m3=float(rho) if valid else None,scale=self.scale,stencil=native.metadata))
        if not valid:
            raise ValueError(explanation)
        return rho


def read_fields(path, fields):
    with np.load(path,allow_pickle=False) as data:
        return {key:data[key].astype(float) for key in fields}


def day_file(hour):
    return FOLDER/'data_view'/f'2023_03_24_{hour:02d}0000.npz'


def native_grid():
    verified={}
    answers=[]
    protected=v91.load(run.ROOT/'experiments/fourcastden_orbit_update_12h_v1/protected_runtime_v2.json')
    for name in ('lat','lon','ilev'):
        path=run.ROOT/f'data/processed/static/{name}.npy'
        relative=str(path.relative_to(run.ROOT))
        run.v98.v96.verify(path,protected[relative])
        verified[relative]=protected[relative]
        answers.append(np.load(path,allow_pickle=False))
    return answers,verified


def field_path(method):
    return run.RAW/f'{"author" if method=="C" else "direct"}_prepared.npz'


def seal_field(method,field,grid):
    path=field_path(method)
    data=dict(lat=grid[0],lon=grid[1])
    if method=='C':
        data.update(den=field.cache['DEN']/1000.,zg=field.cache['ZG']/.01)
    else:
        data.update(rho_si=field.rho,zg=field.height,valid=field.valid)
    with path.open('xb') as handle:
        np.savez(handle,**data)
    return prior.sha(path)


def preflight(field,method):
    ref=run.reference(Time(run.T0,scale='utc'))
    reasons={}
    with (run.RAW/f'{method}_coverage.jsonl').open('x') as handle:
        provider=AuditedProvider(field,lambda row:handle.write(json.dumps(row,allow_nan=False)+'\n'),1.)
        covered60=0
        for i,(epoch,pos) in enumerate(zip(ref.times,ref.positions_m)):
            try:
                provider.density_kg_m3(DensityQuery.from_itrs(epoch,pos))
                covered60+=i%6==0
            except ValueError as exc:
                reason=str(exc)
                reasons[reason]=reasons.get(reason,0)+1
    return dict(total10=len(ref.times),valid10=len(ref.times)-sum(reasons.values()),
                total60=len(run.OUTPUT),valid60=covered60,reasons=reasons)


def author():
    start=time.perf_counter()
    grid,axes=native_grid()
    path=day_file(6)
    run.v98.v96.verify(path,AUTHOR_SHA)
    values=read_fields(path,('DEN','ZG'))
    field=AuthorSnapshot(*grid[:2],values['DEN'],values['ZG'])
    prepared=seal_field('C',field,grid)
    preparation=time.perf_counter()-start
    gate=preflight(field,'C')
    prior.dump(run.EX/'C_field.json',dict(prepared_sha256=prepared,source=str(path.relative_to(run.ROOT)),
         source_sha256=AUTHOR_SHA,snapshot_utc=AUTHOR_TIME,snapshot_age_s=3592,units=['g/cm3','cm'],
         grid_sha256=axes,preparation_wall_s=preparation,gate=gate))


def history():
    first,stop=120,840
    with cdflib.CDF(run.CDF) as data:
        ts=cdflib.cdfepoch.to_datetime(data.varget('time',startrec=first,endrec=stop-1))
        np.testing.assert_array_equal(ts,np.datetime64(run.DAY+'T01:00:00')+
                                      np.arange(720)*np.timedelta64(30,'s'))
        if ts[-1]>=np.datetime64(run.T0):
            raise ValueError('History crosses cutoff')
        with run.CDF.open('rb',buffering=0) as handle:
            density,reads=bounded_density(data,handle,first,stop,(first,stop))
        data_columns={name:data.varget(name,startrec=first,endrec=stop-1)
                      for name in ('longitude','latitude','altitude','validity_flag')}
    return (np.arange(first,stop),ts,dict(data_columns,density=density)),reads


def freeze_correction(field):
    tick=time.perf_counter()
    data,reads=history()
    ids,ts,values=data
    valid,queries=v91.rows_and_queries(data)
    provider=v91.native_bridge(field,'Direct_history')
    rho=np.array([v91.observed_density(q,provider) if good else np.nan for q,good in zip(queries,valid)])
    obs=values['density']
    mask=paired_valid_mask(valid,rho,obs)
    if mask.sum()<v91.MIN_SAMPLES:
        raise ValueError('Insufficient history for E')
    b=float(np.median(np.log(obs[mask])-np.log(rho[mask])))
    correction=LogMedianCorrection(.5*b,int(mask.sum()),cutoff_UTC=run.T0+'Z')
    old_path=V92/'frozen_calibration_parameters.json'
    anchor=prior.read_json(V92/'calibration_freeze_identity.json')
    run.v98.v96.verify(old_path,anchor['sha256'])
    old=prior.read_json(old_path)['coefficients']['F']
    np.testing.assert_array_equal(ids[mask],old['selected_record_ids'])
    np.testing.assert_allclose(correction.multiplier,old['applied_multiplier'],rtol=1e-13,atol=0)
    path=run.RES/'calibration_history.csv'
    prior.table(path,[dict(record=int(i),utc=str(t),valid=bool(m),observed_kg_m3=y,AI_kg_m3=p)
                      for i,t,m,y,p in zip(ids,ts,mask,obs,rho)])
    prior.dump(run.EX/'calibration_freeze_receipt.json',dict(cutoff=run.T0,lambda_fixed=.5,
         b=b,scale=correction.multiplier,n=int(mask.sum()),past_byte_ranges=reads,
         calibration_history_sha256=prior.sha(path),historical_cdf_sha_expected=prior.APPROVED[run.CDF],
         first=str(ts[mask][0]),last=str(ts[mask][-1]),v92_freeze_sha=anchor['sha256'],
         future_label_reads=0,calibration_wall_s=time.perf_counter()-tick))


def direct():
    start=time.perf_counter()
    grid,axes=native_grid()
    runtime_path=FOLDER/f'{run.DAY}_Direct_runtime.json'
    runtime=prior.read_json(runtime_path)
    if (runtime['result_sha256']!=DIRECT_SHA or runtime['result_bytes']!=82372782
        or DIRECT.stat().st_size!=82372782 or runtime['formal_forwards']!=12
        or not prior.read_json(FOLDER/f'{run.DAY}_Direct_prefix_gate.json')['first_six_states_inputs_scalars_raw_exact']):
        raise ValueError('Direct archive contract mismatch')
    protected=prior.read_json(FOLDER/'protected.json')
    aux=[]
    blocks=[]
    for hour in range(1,14):
        path=day_file(hour)
        relative=str(path.resolve().relative_to(run.ROOT))
        expected=protected[relative] if hour<8 else prior.read_json(FOLDER/f'{path.stem}_download.json')['sha256']
        run.v98.v96.verify(path,expected)
        block=read_fields(path,('TLBC','f107d','f107a','Kp'))
        blocks.append(block['TLBC'])
        aux.append(dict(utc=EPOCHS[hour-1],source=relative,sha256=expected,
            scalar_inputs={name:float(block[name].item()) for name in ('f107d','f107a','Kp')},
            TLBC_usage='historical author lower boundary; not asserted available at origin'))
    profile=cProfile.Profile()
    tick=time.perf_counter()
    model=profile.runcall(FourCastDENDensity.from_saved,DIRECT,expected_sha256=DIRECT_SHA,
                         model='Direct',epochs=EPOCHS,lat=grid[0],lon=grid[1],ilev=grid[2],tlbc=np.stack(blocks))
    loader=time.perf_counter()-tick
    names={'decode_physical','reconstruct_native_zg','__getitem__'}
    durations={name:sum(s.totaltime for s in profile.getstats()
                        if getattr(s.code,'co_name',None)==name and
                        (name!='__getitem__' or 'npyio' in s.code.co_filename)) for name in names}
    prepared=seal_field('D',model,grid)
    gate=preflight(model,'D')
    prior.dump(run.EX/'D_field.json',dict(prepared_sha256=prepared,prediction_sha256=DIRECT_SHA,
        source=str(DIRECT.relative_to(run.ROOT)),runtime_sha=prior.sha(runtime_path),grid_sha256=axes,
        preparation_wall_s=time.perf_counter()-start,from_saved_wall_s=loader,
        profiled_subcall_seconds=durations,reconstruction=model.reconstruction_summary,gate=gate))
    prior.dump(run.EX/'input_availability.json',dict(status=['CONDITIONAL_HINDCAST',
        'RETROSPECTIVE_AUXILIARY_INPUTS','AVAILABILITY_UNVERIFIED'],
        future_physical_truth_used=False,future_auxiliary_and_scalars_used=True,
        physical_prediction_hours=EPOCHS,seed=EPOCHS[0],historical_forward_target_hours=EPOCHS[1:],
        hourly_author_TLBC_and_scalar_inputs=aux,other_historical_network_inputs=[
            'target-hour author ULBC/VLBC','target-hour deterministic solar elevation and solar distance factor',
            'year-indexed geomagnetic latitude and longitude from archived static grid'],
        DNSAPOD='historical 0301, nominal publication latency ~21 days, release time unverified',
        NRLMSISE00='retrospective frozen t0 GFZ, centered81 and unclosed daily/current Ap inputs',
        A='TLE_AVAILABILITY_UNVERIFIED',new_forward_count=0,
        historical_GPU=dict(model_load_s=runtime['model_load_s'],preprocessing_s=runtime['read_preprocess_s'],
            forwards=12,forward_sum_s=sum(runtime['GPU_forward_ms'])/1000,
            inference_peak_allocated_bytes=runtime['peak_allocated_bytes'],
            load_peak_allocated_bytes=runtime['loading_peak_allocated_bytes'],
            inference_peak_reserved_bytes=runtime['peak_reserved_bytes']),
        cost_status='END_TO_END_SPEEDUP_NOT_YET_MEASURED'))
    if not gate['reasons']:
        from run_swarm_ai_density_orbit_v102 import run_arc
        origin=prior.read_json(run.EX/'common_initial.json')
        initial=np.array(origin['initial'])
        epoch=Time(run.T0,scale='utc')
        factory=lambda name,log:AuditedProvider(model,log,1.)
        config=prior.read_json(run.SETTINGS)
        rk=run_arc('D','short_rk45',epoch,initial,factory,120)
        dop=run_arc('D','short_dop853',epoch,initial,factory,120,prior.dop853_segment,config['DOP853'])
        difference=float(np.linalg.norm(rk[:,:3]-dop[:,:3],axis=1).max())
        prior.dump(run.EX/'D_numerical_check.json',dict(seconds=120,max_position_difference_m=difference,
                                                        limit_m=.02,passed=difference<=.02))
    freeze_correction(model)


def load_field(method):
    key='C' if method=='C' else 'D'
    info=prior.read_json(run.EX/f'{key}_field.json')
    path=field_path(method)
    run.v98.v96.verify(path,info['prepared_sha256'])
    with np.load(path,allow_pickle=False) as f:
        if key=='C':
            field=AuthorSnapshot(f['lat'],f['lon'],f['den'],f['zg'])
        else:
            field=FourCastDENDensity(EPOCHS,f['lat'],f['lon'],f['rho_si']/1000.,f['zg'],
                source='Direct',height_source=HEIGHT_SOURCE,valid_columns=f['valid'],
                provenance=dict(prediction_SHA256=DIRECT_SHA,future_reference_ZG_used=False))
    return field,info


def worker_provider(method):
    start=time.perf_counter()
    field,info=load_field(method)
    if info['gate']['reasons']:
        raise ValueError(f"Spatial coverage failed: {info['gate']['reasons']}")
    if method in 'DE' and not prior.read_json(run.EX/'D_numerical_check.json')['passed']:
        raise ValueError('Direct numerical gate failed')
    scale=1.
    if method=='E':
        frozen=prior.read_json(run.EX/'calibration_freeze_receipt.json')
        run.v98.v96.verify(run.RES/'calibration_history.csv',frozen['calibration_history_sha256'])
        scale=frozen['scale']
    return lambda log:AuditedProvider(field,log,scale),dict(field_load_and_init_s=time.perf_counter()-start)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('field',choices=('C','D'))
    stage=parser.parse_args().field
    prior.configure_time_data()
    {'C':author,'D':direct}[stage]()
