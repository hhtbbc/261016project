"""V91 bounded Jan 4 engineering experiment with causal observation slices.

Use the existing orbit, native-field, density, correction and scoring kernels.
The original providers retain their external-datum restrictions.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import resource
import time

import astropy.units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time, TimeDelta
import cdflib
import numpy as np

from analyze_fourcastden_swarm_observation_v1 import table
from prepare_fourcastden_swarm_observation_v1 import dump, sha
from run_fourcastden_ideal_update_6h import oldpaths, reference
from atmosphere.causal_density_correction import LogMedianCorrection
from atmosphere.density_interface import DensityQuery
from atmosphere.fourcastden_density import FourCastDENDensity
from atmosphere.msis_density_provider import FrozenGfzDrivers, MsisDensityProvider
from atmosphere.provisional_event_bridge import LABEL, ProvisionalEventBridge
from evaluation.orbit_data import load_sp3_reference
from evaluation.orbit_metrics import rac_errors, summarize_errors
from evaluation.swarm_crossyear import MIN_SAMPLES
from evaluation.swarm_density_comparison import compare_density, paired_valid_mask, quality_mask
from orbit.common_force_model import CommonForceModel
from orbit.dop853_events import dop853_segment
from orbit.drag import DragForce, DragProperties, EarthFixedFrame
from orbit.frames import configure_time_data, transform_state
from orbit.rk45_propagator import propagate
from orbit.sgp4_baseline import read_archive, select_before, propagate as sgp4_propagate
from orbit.two_body import make_state_derivative

ROOT = Path(__file__).resolve().parents[1]
TAG = 'end_to_end_orbit_prediction_v91'
EX = ROOT / 'experiments' / TAG
RES = ROOT / 'results' / TAG
RAW = ROOT / 'data/raw' / TAG
DAY = '2023-01-04'
DAY_ID = DAY.replace('-','')
HIST = np.datetime64(DAY+'T01:00:00','ns')
CDF = ROOT / 'data/raw/fourcastden_swarm_observation_v1/extracted' / (
    f'SW_OPER_DNSAPOD_2__{DAY_ID}T000000_{DAY_ID}T235930_0301.cdf')
DENSITY_METHODS = ('B','C','D','E','F')
ORDER = ('C','D','B','E','F')
DEFAULT_SPANS = (21600,10800,3600)
HARD_WALL = 10800
LABELS = ['ENGINEERING_EXPLORATION','CONDITIONAL_HINDCAST',
          'PROVISIONAL_ORBIT_COMPARISON','PROVISIONAL_SP3_REFERENCED_ORBIT_RESIDUAL',
          'PROVISIONAL_COORDINATE_A','SYNTHETIC_AERODYNAMIC_PARAMETERS',
          'FORCE_MODEL_INCOMPLETE','EXPOSED_HISTORICAL_DEVELOPMENT_DATE']


def load(path):
    return json.loads(path.read_text())


def member(path, role, manifest, expected=None):
    path.resolve().relative_to(ROOT)
    fingerprint = sha(path)
    if expected is not None and fingerprint != expected:
        raise ValueError(f'Unexpected asset hash: {path.name}')
    manifest.append(dict(path=str(path.relative_to(ROOT)), role=role, bytes=path.stat().st_size,
                         sha256=fingerprint))
    return fingerprint


def msis_source(manifest):
    bounds = {'Fobs':('2022-11-25','2023-02-13'), 'ap':('2023-01-01',DAY), 'Ap':(DAY,DAY)}
    sets = {}
    for key, (lo,hi) in bounds.items():
        path = RAW / f'gfz_{key}.json'
        member(path, 'GFZ official '+key, manifest)
        values = load(path)
        at = values['datetime']
        delta = timedelta(hours=3 if key=='ap' else 24)
        first = datetime.fromisoformat(lo).replace(tzinfo=timezone.utc)
        last = datetime.fromisoformat(hi).replace(tzinfo=timezone.utc)+timedelta(days=1)
        expected = [(first+i*delta).isoformat().replace('+00:00','Z')
                    for i in range((last-first)//delta)]
        status = values.get('status',values.get('Apstatus'))
        x = np.asarray(values[key],dtype=float)
        if at != expected or not np.isfinite(x).all() or (x < 0).any():
            raise ValueError('Incomplete GFZ time coverage: '+key)
        if key!='Fobs' and status != ['def']*len(expected):
            raise ValueError('GFZ geomagnetic inputs require definitive status')
        if key=='Fobs' and (x<=0).any():
            raise ValueError('Nonpositive observed F10.7')
        sets[key] = dict(zip(at if key=='ap' else [t[:10] for t in at],x.tolist()))
    path = EX/'msis_driver_frozen.json'
    dump(path,dict(solar_observed_sfu=sets['Fobs'],ap_3hour=sets['ap'],Ap_daily=sets['Ap'],
        status='HINDCAST',coverage=bounds,
        URLs={key:f'https://kp.gfz.de/app/json/?start={lo}T00:00:00Z&end={hi}T23:59:59Z&index={key}'
                  +('' if key=='Fobs' else '&status=def') for key,(lo,hi) in bounds.items()}))
    return MsisDensityProvider(FrozenGfzDrivers(path),version='2.1')


def fields(manifest, failures, timing):
    folder,data,_ = oldpaths(DAY)
    prior = load(folder/'final_delivery_audit.json')
    protected = load(ROOT/'experiments/fourcastden_orbit_update_12h_v1/protected_runtime_v2.json')
    grid = []
    for name in ('lat','lon','ilev'):
        p=ROOT/f'data/processed/static/{name}.npy'
        member(p, 'native axis',manifest,protected.get(str(p.relative_to(ROOT))))
        grid.append(np.load(p, allow_pickle=False))
    lat, lon, ilev = grid
    start = time.perf_counter()
    physical, heights, tlbc = [], [], []
    for hour in range(1,14):
        p = folder/'data_view'/f'{DAY.replace("-","_")}_{hour:02d}0000.npz'
        rel = str(p.resolve().relative_to(ROOT))
        expected = next((v[rel] for v in prior.values() if isinstance(v,dict) and rel in v),None)
        member(p,'author hourly reference DEN/ZG/TLBC',manifest,expected)
        f,z,b = reference(DAY,hour)
        physical.append(f[142:171]); heights.append(z); tlbc.append(b)
    timing['author_read_prepare_s']=time.perf_counter()-start
    epochs=[f'{DAY}T{h:02d}:00:00' for h in range(1,14)]
    start = time.perf_counter()
    result={'C':FourCastDENDensity(epochs,lat,lon,np.stack(physical),np.stack(heights),
               source='Author TIE-GCM',height_source='AUTHOR_REFERENCE_ZG')}
    timing['C_provider_init_s']=time.perf_counter()-start
    try:
        start=time.perf_counter()
        p=data/f'{DAY}_Direct.npz'
        r=load(folder/f'{DAY}_Direct_runtime.json')
        member(p,'saved Jan4 Direct open loop',manifest,r['result_sha256'])
        result['E']=FourCastDENDensity.from_saved(p,expected_sha256=r['result_sha256'],model='Direct',
                             epochs=epochs,lat=lat,lon=lon,ilev=ilev,tlbc=np.stack(tlbc))
        timing.update(E_read_decode_reconstruct_init_s=time.perf_counter()-start,
                      E_historical_forward_GPU_seconds=sum(r['GPU_forward_ms'])/1000,
                      E_historical_forward_count=r['formal_forwards'],
                      E_historical_GPU_model_load_s=r['model_load_s'])
    except (ValueError,FileNotFoundError) as exc:
        failures['E']=failures['F']={'stage':'asset','reason':str(exc)}
    return result


def sampled_cdf(start, stop, ledger, *, stage, cutoff, freeze_path=None):
    """Read only the selected CDF record window; labels never enter the fitter."""
    if stage=='history':
        if not HIST <= start < stop == cutoff:
            raise ValueError('Historical CDF access must end at the exclusive cutoff')
    elif stage=='evaluation':
        if start != cutoff or freeze_path is None or not freeze_path.is_file():
            raise ValueError('Future evaluation requires the frozen parameter receipt')
    else:
        raise ValueError('Unknown CDF access scope')
    with cdflib.CDF(CDF) as cdf:
        ts=cdflib.cdfepoch.to_datetime(cdf.varget('time'))
        if not np.all(np.diff(ts)==np.timedelta64(30,'s')) or not np.all(ts.astype('datetime64[D]')==np.datetime64(DAY)):
            raise ValueError('Unexpected CDF day or time cadence')
        if cdf.varattsget('density')['UNITS']!='kg/m3':
            raise ValueError('Unexpected DNS density units')
        a=int(np.searchsorted(ts,start))
        b=int(np.searchsorted(ts,stop,side='left' if stage=='history' else 'right'))
        v={k:cdf.varget(k,startrec=a,endrec=b-1)
           for k in ('density','validity_flag','longitude','latitude','altitude')}
    if b<=a or (stage=='history' and np.any(ts[a:b]>=cutoff)):
        raise ValueError('Invalid requested CDF slice')
    ledger.append(dict(stage=stage,date=DAY,first_record=a,last_record=b-1,records=b-a,
          first_UTC=str(ts[a]),last_UTC=str(ts[b-1]), density_field='density',
          cutoff_UTC=str(cutoff),role='EXPOSED_HISTORY' if stage=='history' else 'EXPOSED_POST_FREEZE'))
    return np.arange(a,b),ts[a:b],v


def rows_and_queries(record):
    ids, ts, v = record
    good,_ = quality_mask(v['density'],v['validity_flag'])
    loc = EarthLocation.from_geodetic(v['longitude']*u.deg,v['latitude']*u.deg,
                                      v['altitude']*u.m,ellipsoid='GRS80')
    r = np.column_stack([axis.to_value(u.m) for axis in loc.geocentric])
    return good,[DensityQuery.from_itrs(t,pos) for t,pos in zip(Time(ts,scale='utc'),r)]


def native_bridge(provider, name):
    return ProvisionalEventBridge(provider,authorization_label=LABEL,branch_label=name,records=[])


def observed_density(query, provider):
    try:
        return provider.density_kg_m3(query)
    except ValueError:
        return np.nan


def calibration(providers, cutoff, ledger, manifest, timing, failures):
    started=time.perf_counter()
    receipt=EX/'frozen_calibration_parameters.json'
    obs_manifest=load(ROOT/'experiments/fourcastden_swarm_observation_v1/CDF_contracts.json')
    expected=next(x['SHA256'] for x in obs_manifest if Path(x['file']).name==CDF.name)
    fingerprint=member(CDF,'0301 Jan4 exposed slices only',manifest,expected)
    record=sampled_cdf(HIST,cutoff,ledger,stage='history',cutoff=cutoff)
    ids,ts,v=record
    quality,queries=rows_and_queries(record)
    obs=v['density']
    candidates={k:np.array([observed_density(q,native_bridge_instance) if valid else np.nan
                            for q,valid in zip(queries,quality)])
                for k,native_bridge_instance in ((k,native_bridge(providers[k],k)) for k in ('C','E') if k in providers)}
    fitted={}
    history=[]
    for source,name in [('C','D'),('E','F')]:
        if source not in candidates:
            continue
        p=candidates[source]
        mask=paired_valid_mask(quality,p,obs)
        for i in range(len(ts)):
            history.append(dict(method=name,id=int(ids[i]),UTC=str(ts[i]),used=bool(mask[i]),
                                quality_flag=int(v['validity_flag'][i]),observed_kg_m3=obs[i],
                                background_kg_m3=p[i]))
        n=int(mask.sum())
        if n < MIN_SAMPLES:
            failures[name]={'stage':'calibration','reason':f'{n} valid, require {MIN_SAMPLES}'}
            continue
        raw=float(np.median(np.log(obs[mask])-np.log(p[mask])))
        correction=LogMedianCorrection(.5*raw,n,cutoff_UTC=str(cutoff)+'Z')
        fitted[name]=dict(source=source,N=n,b=raw,raw_multiplier=float(np.exp(raw)),
                          applied_multiplier=correction.multiplier,
                          first_UTC=str(ts[mask][0]),last_UTC=str(ts[mask][-1]),
                          selected_record_ids=ids[mask].tolist())
    table(RES/'observation_calibration_history.csv',history)
    dump(receipt,dict(lambda_fixed=.5,minimum_samples=MIN_SAMPLES,
         estimator='equal sample weights; median(log(observed)-log(background)); exp(0.5*b)',
         valid='0301 flag==0; finite positive observed and queried background',
         cutoff_UTC=str(cutoff)+'Z',source_CDF_SHA256=fingerprint,code_SHA256=sha(Path(__file__)),
         calibration_csv_SHA256=sha(RES/'observation_calibration_history.csv'),
         coefficients=fitted,future_density_reads_at_freeze=0))
    timing['history_query_and_calibration_s']=time.perf_counter()-started
    return fitted,receipt


class TimedDensity:
    def __init__(self, name, provider, scale):
        self.api=provider if name=='B' else native_bridge(provider,name)
        self.scale=scale
        self.elapsed=[]
        self.rho=[]
        self.rejected=None

    def density_kg_m3(self,query):
        begin=time.perf_counter()
        try:
            value=self.api.density_kg_m3(query)*self.scale
            if not np.isfinite(value) or value<=0:
                raise ValueError('Invalid scaled online density')
        except ValueError as exc:
            self.rejected=dict(UTC=query.utc.isot,position_itrs_m=query.position_itrs_m.tolist(),
                               reason=str(exc))
            raise
        self.elapsed.append(time.perf_counter()-begin)
        self.rho.append(value)
        return value


def run_arc(name, provider, multiplier, initial, force, frame, output, options, guard, solver=propagate):
    api=TimedDensity(name,provider,multiplier)
    drag=DragForce(frame,api,DragProperties(400.,1.,2.2,'V91 synthetic shared aero'))
    derivative=make_state_derivative([force,drag])
    last=[time.perf_counter()]
    def rhs(t,state):
        guard()
        if time.perf_counter()-last[0]>75:
            print(f'HEARTBEAT {name} t={t:.1f}',flush=True)
            last[0]=time.perf_counter()
        return derivative(t,state)
    tick=time.perf_counter()
    try:
        arc=solver(rhs,initial[:3],initial[3:],(0,float(output[-1])),output,**options)
    except Exception as exc:
        return None,dict(stage='propagation',reason=str(exc),rejected=api.rejected,
                         wall_s=time.perf_counter()-tick,successful_queries_before_failure=len(api.elapsed))
    elapsed=time.perf_counter()-tick
    n=len(api.elapsed)
    avg_drag=[]
    for t, state in zip(output,arc.states):
        d=drag.evaluate(t,state[:3],state[3:])
        avg_drag.append(float(np.linalg.norm(d['acceleration_gcrs_m_s2'])))
    return arc, dict(wall_s=elapsed,nfev=arc.statistics['nfev'],rhs_calls=n,
        density_queries=n,query_mean_s=float(np.mean(api.elapsed[:n])),
        query_p95_s=float(np.percentile(api.elapsed[:n],95)),
        sampled_drag_mean_m_s2=float(np.mean(avg_drag)),
        total_s=time.perf_counter()-tick,peak_single_process_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)


def main():
    started=time.perf_counter()
    for p in (EX,RES,RAW):
        if not p.resolve().is_relative_to(ROOT):
            raise ValueError('Output outside project')
    dump(EX/'execution_once.json',dict(date=DAY,labels=LABELS,no_retry=True))
    manifest,ledger,failures,timing=[],[],{},{}
    generated=configure_time_data()
    shared=ROOT/'configs/provisional_common_force_model.json'
    config=load(shared)
    member(shared,'frozen H6 force and controls',manifest)
    for rel,wanted in config['implementation_sha256'].items():
        member(ROOT/rel,'frozen H6 implementation',manifest,wanted)
    options=config['numerics_tight']
    sp3=next((ROOT/'data/raw/swarm_coordinate_orbit_readiness_v1/extracted').glob('*20230104T235942_0203.sp3'))
    member(sp3,'conditional Jan4 CoM reference',manifest)
    member(sp3.with_suffix('.HDR'),'independent GPS-to-UTC anchor and provenance',manifest)
    orbit=load_sp3_reference([sp3])
    pivot=Time(DAY+'T07:00:00',scale='utc')
    i=int(np.flatnonzero(orbit.times<=pivot)[-1])
    epoch=orbit.times[i]
    cutoff=np.datetime64(epoch.utc.isot,'ns')
    gcrs_p,gcrs_v=transform_state(orbit.positions_m[i:i+1],orbit.velocities_m_s[i:i+1],
                                    orbit.times[i:i+1],'ITRS','GCRS')
    initial=np.r_[gcrs_p[0],gcrs_v[0]]
    dump(EX/'common_initial_state_receipt.json',dict(UTC=epoch.utc.isot,reference_index=i,
         frame=orbit.frame,native_exact_PV=True,sp3_SHA256=manifest[-2]['sha256'],
         initial_vector_SHA256=__import__('hashlib').sha256(initial.astype('<f8').tobytes()).hexdigest(),
         gcrs_unit=['m','m/s'],after_t0_used_for_initialization=False))
    providers=fields(manifest,failures,timing)
    try:
        t=time.perf_counter()
        providers['B']=msis_source(manifest)
        for h in (6,9,12):
            providers['B'].drivers.at(Time(DAY+f'T{h:02}:00:00'))
        timing['B_driver_and_provider_init_s']=time.perf_counter()-t
    except (ValueError,FileNotFoundError) as exc:
        failures['B']=dict(stage='driver',reason=str(exc))
        providers.pop('B',None)
    fit,freeze=calibration(providers,cutoff,ledger,manifest,timing,failures)
    old=load(ROOT/'experiments/fourcastden_orbit_update_12h_v1/D_Reference_tight_runtime.json')
    historical=old['integration_s']/2
    chosen=next(s for s in DEFAULT_SPANS if len(ORDER)*historical*2*s/21600+300 < HARD_WALL)
    # Phase and full common SP3/native density coverage checked before integration/scoring.
    out=np.arange(0,chosen+1,60)
    future_ref=orbit.take_exact(epoch+TimeDelta(out,format='sec'))
    for k,p in tuple(providers.items()):
        try:
            bridge=TimedDensity(k,p,1.)
            for te,r in zip(future_ref.times,future_ref.positions_m):
                bridge.density_kg_m3(DensityQuery.from_itrs(te,r))
        except ValueError:
            failures[k]=dict(stage='reference_path_preflight',rejected=bridge.rejected)
            providers.pop(k)
    end=epoch+TimeDelta(chosen,format='sec')
    dump(EX/'experiment_time_window.json',dict(start_UTC=epoch.utc.isot,end_UTC=end.utc.isot,
        duration_s=chosen,output_interval_s=60,native_initializer_phase_s=float((epoch-pivot).sec),
        history_start_UTC=str(HIST),history_end_exclusive_UTC=str(cutoff),
        historical_one_6h_wall_s=historical,safety_factor=2,selection_rule='longest predicted within budget'))
    dump(EX/'experiment_config.json',dict(labels=LABELS,date=DAY,aero=dict(m_kg=400,Cd=2.2,A_m2=1,wind='zero ITRS'),
         force='H6 EGM2008 40x40 + ERFA Sun/Moon',config_SHA256=sha(shared),tight=options,
         DOP853_short=dict(rtol=2.5e-13,atol=[1e-6]*3+[1e-9]*3,max_step=15.),
         order=ORDER,wall_limit_s=HARD_WALL,RSS_limit_MiB=4096,AI_initial_UTC=DAY+'T01:00:00',
         subsequent_AI_reference_field_updates=0,AI_future_TLBC_auxiliary=True))
    force=CommonForceModel(epoch,chosen)
    frame=EarthFixedFrame(epoch)
    def guard():
        if time.perf_counter()-started>HARD_WALL-45 or resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>4*1024**2:
            raise RuntimeError('V91 resource limit')
    short=np.arange(0,601,60)
    small={}
    print('PRECHECK',epoch.isot,end.isot,'multipliers',{k:v['applied_multiplier'] for k,v in fit.items()},flush=True)
    if 'C' in providers:
        for solver in (propagate,dop853_segment):
            opts=options if solver==propagate else dict(rtol=2.5e-13,atol=[1e-6]*3+[1e-9]*3,max_step=15.)
            arc, report=run_arc('C',providers['C'],1.,initial,force,frame,short,opts,guard,solver)
            small[solver.__name__]=(arc,report)
        if any(arc is None for arc,_ in small.values()):
            failures['C']={'stage':'short_preflight','detail':{k:v for k,(_,v) in small.items()}}
            providers.pop('C')
    statistics, trajectories={},{}
    for name in ORDER:
        key=fit[name]['source'] if name in fit else name
        if key not in providers:
            failures.setdefault(name,dict(stage='preflight',reason='Required qualified provider not available'))
            continue
        scale=fit[name]['applied_multiplier'] if name in fit else 1.
        print('BEGIN',name,flush=True)
        arc, report=run_arc(name,providers[key],scale,initial,force,frame,out,options,guard)
        if arc is None:
            failures[name]=report
            print('FAILED',name,report,flush=True)
            continue
        np.testing.assert_array_equal(arc.states[0],initial)
        trajectories[name]=arc.states
        statistics[name]=report
        np.savez_compressed(RAW/f'{name}_trajectory_local.npz',seconds=out,states=arc.states)
        dump(RAW/f'{name}_runtime_local.json',report)
        print('END',name,report,flush=True)
    tle=RAW/'tle_archive.json'
    try:
        member(tle,'bounded ETH historical TLE lookup',manifest)
        rec=select_before(read_archive(tle),epoch,allow_unverified_availability=True)
        t=time.perf_counter()
        pos,vel,_=sgp4_propagate(rec,future_ref.times)
        pg,vg=transform_state(pos,vel,future_ref.times,'TEME','GCRS')
        trajectories['A']=np.c_[pg,vg]
        statistics['A']=dict(wall_s=time.perf_counter()-t,epoch_UTC=rec.epoch.isot,
                              availability='HISTORICAL_TLE_AVAILABILITY_UNVERIFIED')
    except (ValueError,FileNotFoundError) as exc:
        failures['A']=dict(stage='historical_TLE',reason=str(exc),status='NOT_AVAILABLE')
    table(EX/'source_asset_manifest.csv',manifest)
    dump(EX/'method_failure_log.json',failures)
    dump(EX/'preparation_costs.json',timing|dict(end_to_end_speedup='END_TO_END_SPEEDUP_NOT_YET_MEASURED',
         historical_TIE_same_window_generation_s=None,current_AI_inference_count=0))
    evaluate_orbit(trajectories,statistics,small,future_ref,initial,out)
    evaluate_density(providers,fit,cutoff,np.datetime64(end.isot,'ns'),ledger,freeze)
    table(EX/'data_access_ledger.csv',ledger)
    dump(EX/'run_summary.json',dict(status='ENGINEERING_EXPERIMENT_COMPLETE',completed=list(trajectories),
         wall_s=time.perf_counter()-started,peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
         prediction_group_restarts=0,new_AI_forwards=0,new_TIE_runs=0,science_GATE='BLOCKED'))
    print('V91_COMPLETE',list(trajectories),flush=True)


def evaluate_orbit(trajectories, stats, small, ref, initial, seconds):
    r,v=transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    metrics,horizons,racstats,residuals=[],[],[],[]
    for k,x in trajectories.items():
        delta=x[:,:3]-r
        basis=rac_errors(delta,r,v)
        ep,ev=np.linalg.norm(delta,axis=1),np.linalg.norm(x[:,3:]-v,axis=1)
        m=summarize_errors(delta,basis)
        metrics.append(dict(method=k,samples=len(ep),RMS_m=m['rmse_3d_m'],MAE_norm_m=m['mean_norm_m'],
                            max_m=m['max_norm_m'],terminal_m=m['terminal_m'],velocity_RMS_m_s=float(np.sqrt(np.mean(ev**2)))))
        for name,j in zip('RAC',range(3)):
            racstats.append(dict(method=k,component=name,RMS_m=m['rac_rmse_m'][j],bias_m=m['rac_bias_m'][j],
                                 terminal_m=basis[-1,j],max_abs_m=np.abs(basis[:,j]).max()))
        for h in (0,1,3,6):
            at=np.flatnonzero(seconds==3600*h)
            i=at[0] if len(at) else None
            horizons.append(dict(method=k,hours=h,position_m=ep[i] if i is not None else None,
                                 velocity_m_s=ev[i] if i is not None else None))
        for t,e,q,b in zip(seconds,ep,ev,basis):
            residuals.append(dict(method=k,seconds=t,position_m=e,velocity_m_s=q,R_m=b[0],A_m=b[1],C_m=b[2]))
    if metrics:
        for name,rows in [('orbit_error_metrics',metrics),('orbit_error_by_horizon',horizons),
                          ('rac_error_metrics',racstats),('orbit_residual_timeseries',residuals)]:
            table(RES/f'{name}.csv',rows)
    columns=('wall_s','total_s','nfev','rhs_calls','density_queries','query_mean_s','query_p95_s',
             'sampled_drag_mean_m_s2','peak_single_process_RSS_MiB')
    table(RES/'propagation_resource_usage.csv',[dict(method=k,**{c:s.get(c) for c in columns}) for k,s in stats.items()])
    table(RES/'density_query_performance.csv',[dict(method=k,queries=s['density_queries'],
          mean_s=s['query_mean_s'],p95_s=s['query_p95_s']) for k,s in stats.items() if k!='A'])
    check={'scope':'Jan4 independent 600 s C integration plus prior long-span evidence',
           'full_window_DOP_replayed':False,'short':{k:v for k,(_,v) in small.items()}}
    if len(small)==2 and all(a is not None for a,_ in small.values()):
        a,b=(a for a,_ in small.values())
        check['max_short_position_difference_m']=float(np.linalg.norm(a.states[:,:3]-b.states[:,:3],axis=1).max())
        check['max_short_velocity_difference_m_s']=float(np.linalg.norm(a.states[:,3:]-b.states[:,3:],axis=1).max())
        if 'C' in trajectories:
            check['RK45_short_prefix_difference_m']=float(np.linalg.norm(a.states[:,:3]-trajectories['C'][:11,:3],axis=1).max())
    dump(RES/'numerical_validation.json',check)


def evaluate_density(providers, fit, cutoff, stop, ledger, freeze):
    freeze_sha=sha(freeze)
    record=sampled_cdf(cutoff,stop,ledger,stage='evaluation',cutoff=cutoff,freeze_path=freeze)
    ids,ts,v=record
    quality,queries=rows_and_queries(record)
    obs=v['density']
    prediction={}
    for k,p in providers.items():
        api=p if k=='B' else native_bridge(p,k)
        prediction[k]=np.array([observed_density(q,api) if eligible else np.nan for q,eligible in zip(queries,quality)])
    for k,r in fit.items():
        if r['source'] in prediction:
            prediction[k]=prediction[r['source']]*r['applied_multiplier']
    assert sha(freeze)==freeze_sha
    elapsed=(ts-cutoff)/np.timedelta64(1,'h')
    windows={'prefix_1h':elapsed<=1,'prefix_3h':elapsed<=3,'prefix_6h':elapsed<=6,
             'segment_0_1h':elapsed<=1,'segment_1_3h':(elapsed>1)&(elapsed<=3),
             'segment_3_6h':(elapsed>3)&(elapsed<=6)}
    common=paired_valid_mask(quality,*prediction.values())
    rows=[]
    for k,p in prediction.items():
        own=paired_valid_mask(quality,p)
        for name,interval in windows.items():
            for key,mask in [('own',own),('common',common)]:
                eligible=quality & interval
                keep=mask & interval
                rows.append(dict(method=k,window=name,mask=key,eligible=int(eligible.sum()),
                                 invalid=int(eligible.sum()-keep.sum()),
                                 coverage=float(keep.sum()/eligible.sum()) if eligible.any() else None,
                                 **compare_density(p[keep],obs[keep])))
    if rows:
        table(RES/'density_comparison_metrics.csv',rows)
    table(RES/'density_timeseries.csv',[dict(id=int(ids[i]),UTC=str(ts[i]),hours=elapsed[i],
          quality_valid=bool(quality[i]),common=bool(common[i]),observed_kg_m3=obs[i],
          **{f'{k}_kg_m3':prediction[k][i] for k in prediction}) for i in range(len(ids))])


if __name__=='__main__':
    main()
