"""V113: bounded density fitting followed by one same-initial-state B4 propagation."""
import hashlib
import sys
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from astropy.coordinates import EarthLocation
from astropy.time import Time
import astropy.units as u
import cdflib
import numpy as np

from atmosphere.causal_density_correction import LogMedianCorrection
from evaluation.swarm_density_comparison import quality_mask
from run_swarm_causal_density_forecast_v99 import read_window
import run_swarm_historical_fast_orbit_v112 as prior

core, ROOT = prior.core, prior.ROOT
TAG='swarm_density_initial_increment_v113'
EX, RAW, RES=(ROOT/base/TAG for base in ('experiments','data/raw','results'))
STEM='SW_OPER_DNSAPOD_2__20260621T000000_20260621T235930_0301'
CDF=RAW/(STEM+'.cdf')
T0='2026-06-21T04:33:02Z'


def explicit_utc(value):
    stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
    if stamp.utcoffset() is None or stamp.utcoffset().total_seconds()!=0:
        raise ValueError('Explicit UTC required')
    return np.datetime64(stamp.replace(tzinfo=None),'ns')


def fit_window(utc, observed, background, good, *, calibration_start, cutoff, minimum_count, minimum_span_s):
    t=np.asarray(utc,dtype='datetime64[ns]')
    obs,pred,quality=np.asarray(observed,float),np.asarray(background,float),np.asarray(good,bool)
    start,end=map(explicit_utc,(calibration_start,cutoff))
    if t.ndim!=1 or start>=end or any(a.shape!=t.shape for a in (obs,pred,quality)):
        raise ValueError('Expected aligned historical samples and valid UTC bounds')
    if np.isnat(t).any() or np.any(np.diff(t)<=np.timedelta64(0,'ns')):
        raise ValueError('Expected unique increasing timestamps')
    mask=(t>=start)&(t<end)&quality&np.isfinite(obs)&(obs>0)&np.isfinite(pred)&(pred>0)
    keep=t[mask]
    if len(keep)<max(2,minimum_count) or (keep[-1]-keep[0])/np.timedelta64(1,'s')<minimum_span_s:
        raise ValueError('Insufficient paired count or temporal span')
    residual=np.log(obs[mask])-np.log(pred[mask])
    return LogMedianCorrection(.5*float(np.median(residual)),len(residual),cutoff),mask


def inherit():
    path=prior.EX/'experiment_config.json'
    cfg=core.read_json(path)
    if cfg['t0']!='2026-06-21T04:33:02.000' or cfg['RK45']!=prior.RK45:
        raise ValueError('Unexpected inherited epoch or integrator')
    if (cfg['mass_kg'],cfg['cd'],cfg['area_m2'],cfg['wind'],cfg['duration_s'],cfg['step_s'])!=(400,2.2,1,'zero ITRS',21600,60):
        raise ValueError('Unexpected inherited propagation settings')
    expected='41f9cebfde44b9989555192a390e5369e257ed42eb0c9c0ed14f10f1f2bb0930'
    if prior.digest(cfg['GCRS_si'])!=cfg['initial_sha256'] or cfg['initial_sha256']!=expected:
        raise ValueError('B0 initial state changed')
    for name,sha in cfg['assets'].items():
        if 'SP3ACOM' not in name and core.sha(ROOT/name)!=sha:
            raise ValueError('Inherited asset changed: '+name)
    provenance=core.read_json(prior.EX/'execution_provenance.json')
    if provenance['config_sha256']!=core.sha(path) or any(
        core.sha(ROOT/name)!=check for name,check in provenance['software_and_force_sha256'].items()
    ):
        raise ValueError('Inherited provenance mismatch')
    d=cfg['frozen_driver']
    if (d['f107_previous_day'],d['f107a_centered81'],d['ap'])!=(112.5,133.86049382716047,[4,5,4,5,6,6,6.875]):
        raise ValueError('Inherited weather vector changed')
    assets={str(path.relative_to(ROOT)):core.sha(path)}
    for method in ('B0','B3'):
        track=prior.RAW/f'full_{method}.npz'
        receipt=core.read_json(prior.EX/f'{method}_run.json')
        if core.sha(track)!=receipt['trajectory_SHA256']:
            raise ValueError('Baseline trajectory changed')
        with np.load(track,allow_pickle=False) as saved:
            np.testing.assert_array_equal(saved['seconds'],prior.SECONDS)
            np.testing.assert_allclose(saved['states'][0],cfg['GCRS_si'],rtol=0,atol=1e-8)
        assets[str(track.relative_to(ROOT))]=receipt['trajectory_SHA256']
    return cfg,assets


def baseline(cfg):
    return core.Msise00Provider(prior.ConstantDrivers(prior.MsisDrivers(**cfg['frozen_driver'])))


def unpack():
    archive=RAW/(STEM+'.ZIP')
    receipt=core.read_json(EX/'dnsapod_download.json')
    if core.sha(archive)!=receipt['sha256']:
        raise ValueError('DNSAPOD download SHA mismatch')
    with ZipFile(archive) as z:
        if set(z.namelist())!={STEM+'.cdf',STEM+'.HDR'} or len(z.infolist())!=2 or sum(m.file_size for m in z.infolist())>4*1024**2 or z.testzip() is not None:
            raise ValueError('Unexpected DNSAPOD ZIP')
        for member in z.infolist():
            path=RAW/member.filename
            content=z.read(member)
            if path.exists():
                if hashlib.sha256(content).hexdigest()!=core.sha(path):
                    raise ValueError('Extracted file differs')
            else:
                with path.open('xb') as out:
                    out.write(content)
    hdr=ElementTree.parse(RAW/(STEM+'.HDR'))
    for key,expected in [('File_Name',STEM),('Mission','Swarm'),('File_Type','DNSAPOD_2_'),('File_Version','0301'),
                         ('Validity_Start','UTC=2026-06-21T00:00:00'),('Validity_Stop','UTC=2026-06-21T23:59:30')]:
        if hdr.findtext('.//'+key)!=expected:
            raise ValueError('Unexpected HDR field '+key)
    hapi=ROOT/'data/raw/fourcastden_swarm_observation_v1/HAPI_info.json'
    pars={p['name']:p['description'] for p in core.read_json(hapi)['parameters']}
    if any('GRS80' not in pars[key] for key in ('Latitude_GD','Longitude_GD','Height_GD')) or '0 = nominal data' not in pars['validity_flag']:
        raise ValueError('Coordinate or quality authority not confirmed')
    return dict(cdf_sha256=core.sha(CDF),archive_sha256=core.sha(archive),
                hdr_sha256=core.sha(RAW/(STEM+'.HDR')),hapi_contract_sha256=core.sha(hapi),
                creation_utc=hdr.findtext('.//Creation_Date'),availability='AVAILABILITY_UNVERIFIED',
                product='Swarm-A DNSAPOD 0301',coordinates='GRS80 geodetic ellipsoid to WGS84',
                time_system='UTC',density_unit='kg/m3',cadence_s=30)


def prediction_pairs(cfg,start,stop,*,history):
    left,right=map(explicit_utc,(start,stop))
    boundary=explicit_utc(T0)
    if not (left<right and (right<=boundary if history else left>=boundary)):
        raise ValueError('Label read crosses role boundary')
    midnight=np.datetime64('2026-06-21T00:00:00','ns')
    nominal=midnight+np.arange(2880)*np.timedelta64(30,'s')
    indices=np.flatnonzero((nominal>=left)&(nominal<right if history else nominal<=right))
    first,last=int(indices[0]),int(indices[-1])+1
    begin=time.perf_counter()
    with cdflib.CDF(CDF) as cdf:
        if cdf.globalattsget()['TIME SYSTEM']!=['UTC']:
            raise ValueError('Unexpected CDF time system')
        obs,reads=read_window(cdf,CDF,'2026-06-21',first,last)
        cols={}
        for key,unit in [('latitude','deg'),('longitude','deg'),('altitude','m'),('validity_flag',None)]:
            if unit and cdf.varattsget(key)['UNITS']!=unit:
                raise ValueError('Unexpected coordinate unit')
            cols[key]=cdf.varget(key,startrec=first,endrec=last-1)
    good,_=quality_mask(obs,cols['validity_flag'])
    lat,lon,alt=[cols[k] for k in ('latitude','longitude','altitude')]
    good &= np.isfinite(lat)&np.isfinite(lon)&np.isfinite(alt)&(abs(lat)<=90)&(abs(lon)<=360)&(alt>=0)&(alt<=1e6)
    xyz=EarthLocation.from_geodetic(lon[good]*u.deg,lat[good]*u.deg,alt[good]*u.m,ellipsoid='GRS80')
    lonw,latw,altw=xyz.to_geodetic('WGS84')
    pred=np.full(len(indices),np.nan)
    utc=nominal[indices]
    read_s=time.perf_counter()-begin
    if np.any(good):
        pred[good]=[r.rho_kg_m3 for r in baseline(cfg).query_batch(
            Time(utc[good],format='datetime64',scale='utc'),lonw.deg,latw.deg,altw.to_value(u.m))]
    return utc,obs,pred,good,dict(role='calibration' if history else 'evaluation',
        permitted_records=[first,last],density_reads=reads,read_and_coordinates_s=read_s),cols


class ScaledDensity:
    def __init__(self, model, multiplier):
        if not np.isfinite(multiplier) or multiplier<=0:
            raise ValueError('Invalid frozen multiplier')
        self.model,self.multiplier=model,multiplier

    def density_kg_m3(self, query):
        value=self.multiplier*self.model.density_kg_m3(query)
        if not np.isfinite(value) or value<=0:
            raise ValueError('Invalid corrected density')
        return value


def freeze():
    start=time.perf_counter()
    cfg,assets=inherit()
    product=unpack()
    protocol=core.read_json(EX/'protocol.json')
    utc,obs,pred,good,access,cols=prediction_pairs(cfg,protocol['calibration_start'],T0,history=True)
    core.dump(EX/'calibration_access.json',access)
    tick=time.perf_counter()
    correction,paired=fit_window(utc,obs,pred,good,calibration_start=protocol['calibration_start'],
        cutoff=T0,minimum_count=int(np.ceil(protocol['minimum_paired_coverage']*len(utc))),
        minimum_span_s=protocol['minimum_paired_span_s'])
    fit_s=time.perf_counter()-tick
    samples=RAW/'calibration_samples.npz'
    with samples.open('xb') as out:
        np.savez_compressed(out,utc=utc,observed=obs,background=pred,paired=paired,**cols)
    core.dump(EX/'calibration_freeze.json',dict(asdict(correction),multiplier=correction.multiplier,
        coverage=float(paired.mean()),nominal=len(utc),span_s=float((utc[paired][-1]-utc[paired][0])/np.timedelta64(1,'s')),
        start=protocol['calibration_start'],product=product,inherited_sha256=assets,
        sample_sha256=core.sha(samples),protocol_sha256=core.sha(EX/'protocol.json'),
        coefficient_compute_s=fit_s,preparation_wall_s=time.perf_counter()-start,
        drivers=cfg['frozen_driver']))
    print('FROZEN',correction,correction.multiplier,flush=True)


def run():
    receipt_path=EX/'B4_execution_once.json'
    if receipt_path.exists():
        raise ValueError('B4 one-shot receipt exists')
    start=time.perf_counter()
    cfg,assets=inherit()
    path=EX/'calibration_freeze.json'
    frozen=core.read_json(path)
    if (assets!=frozen['inherited_sha256'] or core.sha(EX/'protocol.json')!=frozen['protocol_sha256']
            or core.sha(RAW/'calibration_samples.npz')!=frozen['sample_sha256']):
        raise ValueError('Calibration freeze identity mismatch')
    epoch=Time(cfg['t0'],scale='utc')
    initial=np.asarray(cfg['GCRS_si'])
    force,frame=core.CommonForceModel(epoch,21600),core.EarthFixedFrame(epoch)
    force.earth,rotation,gravity=prior.timed_earth(epoch,prior.kernel())
    density=ScaledDensity(baseline(cfg),frozen['multiplier'])
    # Single interface evaluation at the shared state, with no reference or future observations.
    drag=core.DragForce(frame,density,core.DragProperties(400.,1.,2.2,'V113 synthetic'))
    drag.evaluate(0.,initial[:3],initial[3:])
    core.dump(receipt_path,dict(calibration_sha256=core.sha(path),initial_sha256=cfg['initial_sha256'],
        model='V112 baseline multiplied by frozen scalar; online B4 positions',no_retry=True))
    prep=time.perf_counter()-start
    timing={}
    def measured(*args,**kwargs):
        before=time.perf_counter()
        result=core.propagate(*args,**kwargs)
        timing['integration_s']=time.perf_counter()-before
        return result
    core.RAW=RAW
    core.run_arc('B4','full',measured,prior.RK45,epoch,initial,force,frame,lambda name,log:density,21600)
    results=core.read_json(RAW/'full_B4.json')
    core.dump(EX/'B4_run.json',dict(results,**timing,preparation_s=prep,
        output_and_logging_overhead_s=results['wall_s']-timing['integration_s'],
        worker_wall_s=time.perf_counter()-start,output_density_queries=361,
        preflight_density_queries=1,calibration_sha256=core.sha(path),
        earth_rotation=rotation.stats(),gravity=gravity.stats()))


if __name__=='__main__':
    core.configure_time_data()
    {'freeze':freeze,'B4':run}[sys.argv[1]]()
