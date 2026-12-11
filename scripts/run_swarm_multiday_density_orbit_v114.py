"""Two frozen historical windows, with one-shot propagation and bounded observation reads."""
import argparse
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
import resource
import time
import traceback
from xml.etree import ElementTree
from zipfile import ZipFile

from astropy.coordinates import EarthLocation
from astropy.time import Time, TimeDelta
import astropy.units as u
import cdflib
import numpy as np

import run_swarm_historical_fast_orbit_v112 as v112
import run_swarm_density_initial_increment_v113 as v113

core, ROOT = v112.core, v112.ROOT
TAG = 'swarm_multiday_density_orbit_v114'
EX, RAW, RES = (ROOT/base/TAG for base in ('experiments','data/raw','results'))
DAYS = ('20260622','20260623')
METHODS = ('B0','B3','B4')


@dataclass(frozen=True)
class Window:
    day: str

    def __post_init__(self):
        if self.day not in DAYS:
            raise ValueError('Unknown V114 window')

    @property
    def ex(self):
        return EX/self.day

    @property
    def raw(self):
        return RAW/self.day

    @property
    def result(self):
        return RES/self.day

    @property
    def prereg(self):
        return core.read_json(EX/'protocol.json')['windows'][self.day]

    @property
    def stem(self):
        return f'SW_OPER_DNSAPOD_2__{self.day}T000000_{self.day}T235930_0301'

    @property
    def cdf(self):
        return self.raw/(self.stem+'.cdf')


def select_tle(records, epoch):
    eligible=[r for r in records if 0 <= (epoch-r[0].epoch).sec <= 3*86400]
    if not eligible:
        raise ValueError('No verified TLE within fixed three-day lookback')
    return min(eligible,key=lambda x:(-x[0].epoch.jd,x[1].get('date_collected',''),x[0].line1,x[0].line2))


def unpack(w, name, extensions):
    path=w.raw/name
    expected=core.read_json(w.ex/'download.json')[name]
    if core.sha(path)!=expected.get('sha256'):
        raise ValueError('Archive SHA differs from receipt')
    members={Path(name).stem+ext for ext in extensions}
    with ZipFile(path) as archive:
        entries=archive.infolist()
        if (len(entries)!=len(members) or set(archive.namelist())!=members
                or sum(m.file_size for m in entries)>8*1024**2 or archive.testzip() is not None):
            raise ValueError('Unexpected ZIP contents or CRC')
        for member in entries:
            target=w.raw/member.filename
            payload=archive.read(member)
            if target.exists():
                if target.read_bytes()!=payload:
                    raise ValueError('Extracted bytes differ from archive')
            else:
                with target.open('xb') as out:
                    out.write(payload)
    return path


def frozen_config(w):
    path=w.ex/'config.json'
    cfg=core.read_json(path)
    if (cfg['day']!=w.day or cfg['window']!=w.prereg or cfg['protocol_sha256']!=core.sha(EX/'protocol.json')
            or v112.digest(cfg['GCRS_si'])!=cfg['initial_sha256'] or cfg['RK45']!=v112.RK45):
        raise ValueError('Frozen configuration does not match selected window')
    return cfg


def calibration_for(w,cfg):
    receipt=core.read_json(w.ex/'calibration.json')
    if (receipt['day']!=w.day or receipt['config_sha256']!=core.sha(w.ex/'config.json')
            or receipt['cutoff_UTC']!=cfg['window']['t0']
            or receipt['sample_sha256']!=core.sha(w.raw/'calibration_samples.npz')
            or receipt['driver_sha256']!=cfg['driver_sha256']):
        raise ValueError('Calibration does not match the selected window')
    return receipt


def prepare_config(w):
    tick=time.perf_counter()
    reg=w.prereg
    source=v112.EX/'candidate_windows.json'
    if (reg['t0']!=core.read_json(source)['windows'][w.day]['t0']
            or core.sha(source)!=core.read_json(EX/'protocol.json')['source_candidate_sha256']):
        raise ValueError('Preregistered start changed')
    epoch=Time(datetime.fromisoformat(reg['t0']),scale='utc')
    table,_=core.configure_time_data()
    eop=v112.check_eop(epoch+TimeDelta([-1,0,21600,21601],format='sec'),table)
    archive=unpack(w,reg['sp3']['name'],('.sp3','.HDR'))
    ref=archive.with_suffix('.sp3')
    reference=v112.reference_grid(ref,epoch)
    observations=core.FrozenGfzDrivers(v112.RAW/'gfz_normalized.json')
    # Re-derive from the three official, already archived payloads to verify the normalization.
    normalized=dict(solar_observed_sfu=v112.weather('Fobs'),ap_3hour=v112.weather('ap'),Ap_daily=v112.weather('Ap'))
    if normalized!=core.read_json(observations.path):
        raise ValueError('GFZ source/normalized asset mismatch')
    driver=observations.at(epoch)
    tle,record,origin=select_tle(list(v112.archive_records()),epoch)
    conversion_start=time.perf_counter()
    p,v,_=v112.sgp4(tle,Time([epoch]))
    pg,vg=core.transform_state(p,v,Time([epoch]),'TEME','GCRS')
    state=np.r_[pg[0],vg[0]]
    conversion=time.perf_counter()-conversion_start
    tlepath=w.raw/'selected.tle'
    with tlepath.open('x') as out:
        out.write(tle.line1+'\n'+tle.line2+'\n')
    list_files=[archive,ref,ref.with_suffix('.HDR'),tlepath,origin,observations.path,core.H6,
                ROOT/'logs/20261020_frozen_time_data.json',*[v112.RAW/(k+'.json') for k in ('Fobs','ap','Ap')]]
    core.dump(w.ex/'config.json',dict(day=w.day,window=reg,labels=v112.LABELS,RK45=v112.RK45,
        protocol_sha256=core.sha(EX/'protocol.json'),reference=str(ref.relative_to(ROOT)),reference_info=reference,eop=eop,
        TLE=dict(lines=[tle.line1,tle.line2],epoch=tle.epoch.isot,age_hours=(epoch-tle.epoch).sec/3600,
                 archive_record=record,publication_utc=None,source=str(origin.relative_to(ROOT))),
        GCRS_si=state.tolist(), TEME_si=np.r_[p[0],v[0]].tolist(),initial_sha256=v112.digest(state),
        frozen_driver=asdict(driver),driver_sha256=observations.sha256,required_centered81=81,required_3h_ap_slots=20,
        mass_kg=400,cd=2.2,area_m2=1,wind='zero ITRS',model='NRLMSISE-00 version=0',
        propagation_s=21600,output_step_s=60,initial_conversion_s=conversion,preparation_s=time.perf_counter()-tick,
        assets={str(p.relative_to(ROOT)):core.sha(p) for p in list_files}))


def check_dns(w):
    archive=unpack(w,w.stem+'.ZIP',('.cdf','.HDR'))
    path=w.raw/(w.stem+'.HDR')
    hdr=ElementTree.parse(path)
    iso=f'{w.day[:4]}-{w.day[4:6]}-{w.day[6:]}'
    for key,value in [('File_Name',w.stem),('Mission','Swarm'),('File_Type','DNSAPOD_2_'),('File_Version','0301'),
                      ('Validity_Start',f'UTC={iso}T00:00:00'),('Validity_Stop',f'UTC={iso}T23:59:30')]:
        if hdr.findtext('.//'+key)!=value:
            raise ValueError('DNSAPOD HDR identity mismatch at '+key)
    hapi=ROOT/'data/raw/fourcastden_swarm_observation_v1/HAPI_info.json'
    pars={p['name']:p['description'] for p in core.read_json(hapi)['parameters']}
    if any('GRS80' not in pars[k] for k in ('Latitude_GD','Longitude_GD','Height_GD')) or '0 = nominal data' not in pars['validity_flag']:
        raise ValueError('No verified coordinates or nominal flag definition')
    return dict(zip_sha256=core.sha(archive),cdf_sha256=core.sha(w.cdf),hdr_sha256=core.sha(path),
                hapi_sha256=core.sha(hapi),creation_utc=hdr.findtext('.//Creation_Date'),
                satellite='Swarm-A',version='0301',cadence_s=30,density_unit='kg/m3',time_system='UTC',
                coordinates='GRS80 product geodetic converted to WGS84',availability='AVAILABILITY_UNVERIFIED')


def sample_window(cfg,history):
    reg=cfg['window']
    start,cutoff,end=(v113.explicit_utc(reg[key]) for key in ('calibration_start','t0','end'))
    if (str(cutoff)[:10].replace('-','')!=cfg['day'] or cutoff-start!=np.timedelta64(3,'h')
            or end-cutoff!=np.timedelta64(6,'h')):
        raise ValueError('Invalid observation window')
    nominal=cutoff.astype('datetime64[D]')+np.arange(2880)*np.timedelta64(30,'s')
    indices=np.flatnonzero((nominal>=start)&(nominal<cutoff) if history else (nominal>=cutoff)&(nominal<=end))
    if len(indices)!=(360 if history else 720):
        raise ValueError('Unexpected number of nominal samples')
    return nominal[indices],int(indices[0]),int(indices[-1])+1


def pairs(w,cfg,*,history):
    tick=time.perf_counter()
    if cfg['day']!=w.day or cfg['window']!=w.prereg:
        raise ValueError('Observation source and configuration refer to different windows')
    utc,first,last=sample_window(cfg,history)
    with cdflib.CDF(w.cdf) as cdf:
        if cdf.globalattsget()['TIME SYSTEM']!=['UTC']:
            raise ValueError('Unexpected CDF time system')
        obs,reads=v113.read_window(cdf,w.cdf,str(utc[0])[:10],first,last)
        coords={}
        for key,unit in [('latitude','deg'),('longitude','deg'),('altitude','m'),('validity_flag',None)]:
            if unit and cdf.varattsget(key)['UNITS']!=unit:
                raise ValueError('Unexpected coordinate unit')
            coords[key]=cdf.varget(key,startrec=first,endrec=last-1)
    good,_=v113.quality_mask(obs,coords['validity_flag'])
    lat,lon,alt=(coords[k] for k in ('latitude','longitude','altitude'))
    good &= np.isfinite(lat)&np.isfinite(lon)&np.isfinite(alt)&(abs(lat)<=90)&(abs(lon)<=360)&(alt>=0)&(alt<=1e6)
    geo=EarthLocation.from_geodetic(lon[good]*u.deg,lat[good]*u.deg,alt[good]*u.m,ellipsoid='GRS80')
    lonw,latw,altw=geo.to_geodetic('WGS84')
    read_s=time.perf_counter()-tick
    pred=np.full(len(obs),np.nan)
    if np.any(good):
        pred[good]=[r.rho_kg_m3 for r in v113.baseline(cfg).query_batch(
            Time(utc[good],format='datetime64',scale='utc'),lonw.deg,latw.deg,altw.to_value(u.m))]
    return utc,obs,pred,good,coords,dict(role='history' if history else 'holdout',permitted_records=[first,last],
              density_reads=reads,read_coordinates_s=read_s,read_and_query_s=time.perf_counter()-tick)


def calibrate(w):
    tick=time.perf_counter()
    cfg=frozen_config(w)
    product=check_dns(w)
    utc,obs,pred,good,coords,access=pairs(w,cfg,history=True)
    core.dump(w.ex/'calibration_access.json',access)
    before=time.perf_counter()
    cal,mask=v113.fit_window(utc,obs,pred,good,calibration_start=cfg['window']['calibration_start'],
           cutoff=cfg['window']['t0'],minimum_count=288,minimum_span_s=6000)
    fit_s=time.perf_counter()-before
    samples=w.raw/'calibration_samples.npz'
    with samples.open('xb') as out:
        np.savez_compressed(out,utc=utc,observed=obs,background=pred,paired=mask,**coords)
    core.dump(w.ex/'calibration.json',dict(asdict(cal),day=w.day,multiplier=cal.multiplier,
        coverage=float(mask.mean()),nominal=len(mask),span_s=float((utc[mask][-1]-utc[mask][0])/np.timedelta64(1,'s')),
        sample_sha256=core.sha(samples),config_sha256=core.sha(w.ex/'config.json'),driver_sha256=cfg['driver_sha256'],
        product=product,coefficient_s=fit_s,calibration_wall_s=time.perf_counter()-tick))


def run_method(w,method):
    tick=time.perf_counter()
    marker=w.ex/f'{method}_once.json'
    if marker.exists():
        raise ValueError('Method already started')
    cfg=frozen_config(w)
    for name,checksum in cfg['assets'].items():
        if 'SP3ACOM' not in name and core.sha(ROOT/name)!=checksum:
            raise ValueError('Frozen propagation input changed')
    conf_sha=core.sha(w.ex/'config.json')
    epoch=Time(datetime.fromisoformat(cfg['window']['t0']),scale='utc')
    initial=np.asarray(cfg['GCRS_si'])
    calibration_sha=None
    if method=='B4':
        cal=calibration_for(w,cfg)
        calibration_sha=core.sha(w.ex/'calibration.json')
    if method=='B3':
        tle=v112.parse_tle(*cfg['TLE']['lines'])
    else:
        force=core.CommonForceModel(epoch,21600)
        force.earth,rotation,gravity=v112.timed_earth(epoch,v112.kernel())
        frame=core.EarthFixedFrame(epoch)
        density=v113.baseline(cfg)
        if method=='B4':
            density=v113.ScaledDensity(density,cal['multiplier'])
        drag=core.DragForce(frame,density,core.DragProperties(400.,1.,2.2,'V114 synthetic'))
        drag.evaluate(0.,initial[:3],initial[3:])
    core.dump(marker,dict(day=w.day,method=method,initial_sha256=cfg['initial_sha256'],config_sha256=conf_sha,
                         calibration_sha256=calibration_sha,no_retry=True))
    prep=time.perf_counter()-tick
    if method=='B3':
        times=epoch+TimeDelta(v112.SECONDS,format='sec')
        started=time.perf_counter()
        p,v,_=v112.sgp4(tle,times)
        integration_s=time.perf_counter()-started
        p,v=core.transform_state(p,v,times,'TEME','GCRS')
        states=np.column_stack((p,v))
        np.testing.assert_allclose(states[0],initial,rtol=0,atol=1e-8)
        path=w.raw/'full_B3.npz'
        with path.open('xb') as out:
            np.savez_compressed(out,seconds=v112.SECONDS,states=states)
        receipt=dict(wall_s=time.perf_counter()-started,nfev=0,successful_rhs_density_queries=0,
                     output_density_queries=0,trajectory_SHA256=core.sha(path),
                     peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    else:
        timing={}
        def solver(*args,**kwargs):
            started=time.perf_counter()
            result=core.propagate(*args,**kwargs)
            timing['integration_s']=time.perf_counter()-started
            return result
        original=core.RAW
        try:
            core.RAW=w.raw
            core.run_arc(method,'full',solver,v112.RK45,epoch,initial,force,frame,lambda n,log:density,21600)
        finally:
            core.RAW=original
        integration_s=timing['integration_s']
        receipt=dict(core.read_json(w.raw/f'full_{method}.json'),output_density_queries=361,
                     preflight_density_queries=1,earth_rotation=rotation.stats(),gravity=gravity.stats())
    core.dump(w.ex/f'{method}_run.json',dict(receipt,day=w.day,method=method,config_sha256=conf_sha,
        calibration_sha256=calibration_sha,integration_s=integration_s,
        method_preparation_s=prep,worker_wall_s=time.perf_counter()-tick,
        post_propagation_s=receipt['wall_s']-integration_s))
    print('COMPLETE',w.day,method,flush=True)


def prepare(w):
    status={}
    try:
        prepare_config(w)
    except Exception:
        core.dump(w.ex/'admission.json',dict(B0='BLOCKED',B3='BLOCKED',B4='BLOCKED',reason=traceback.format_exc().replace(str(ROOT)+"/","")))
        return
    status.update(B0='ADMITTED',B3='ADMITTED')
    try:
        calibrate(w)
    except Exception:
        status.update(B4='BLOCKED',reason=traceback.format_exc().replace(str(ROOT)+"/",""))
    else:
        status.update(B4='ADMITTED')
    core.dump(w.ex/'admission.json',status)
    print(w.day,status,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('day',choices=DAYS)
    parser.add_argument('command',choices=('prepare',*METHODS))
    a=parser.parse_args()
    window=Window(a.day)
    if a.command=='prepare':
        prepare(window)
    elif core.read_json(window.ex/'admission.json')[a.command]=='ADMITTED':
        core.configure_time_data()
        run_method(window,a.command)
    else:
        print('BLOCKED',a.day,a.command,flush=True)
