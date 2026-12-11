"""V112 historical input freeze and independent one-shot TLE propagation."""
from dataclasses import asdict
from datetime import datetime, timedelta
from importlib.metadata import version
import json
from pathlib import Path
import resource
import sys
import time
from xml.etree import ElementTree
from zipfile import ZipFile

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_density_orbit_replay_v95 as core
from run_swarm_initial_state_comparison_v106 import kernel, timed_earth
from run_swarm_3d_density_orbit_v100 import ConstantDrivers
from run_swarm_sgp4_rk45_comparison_v98 import digest
from atmosphere.msis_density_provider import MsisDrivers
from orbit.frames import check_eop, gps_calendar_to_time
from orbit.sgp4_baseline import parse_tle, propagate as sgp4
from orbit.two_body import make_state_derivative

ROOT = core.ROOT
TAG = 'swarm_historical_fast_orbit_v112'
EX, RES, RAW = (ROOT / folder / TAG for folder in ('experiments', 'results', 'data/raw'))
SECONDS = np.arange(0, 21601, 60)
RK45 = dict(rtol=1e-12, atol=[1e-5]*3+[1e-8]*3, max_step=15)
LABELS = ['ENGINEERING_EXPLORATION', 'CONDITIONAL_HINDCAST', 'PROVISIONAL_ORBIT_COMPARISON',
          'AVAILABILITY_UNVERIFIED', 'SYNTHETIC_AERODYNAMIC_PARAMETERS',
          'FORCE_MODEL_INCOMPLETE', 'PROVISIONAL_EPHEMERIS']


def weather(kind):
    path = RAW / (kind + '.json')
    data = core.read_json(path)
    times, values = data['datetime'], data[kind]
    if len(times) != len(values) or len(set(times)) != len(times):
        raise ValueError('Invalid GFZ history')
    status = data.get('Apstatus' if kind == 'Ap' else 'status')
    if kind != 'Fobs' and status != ['def'] * len(times):
        raise ValueError('Definitive GFZ ap/Ap required')
    return {t if kind == 'ap' else t[:10]: value for t, value in zip(times, values)
            if value is not None and np.isfinite(value) and (value > 0 if kind == 'Fobs' else value >= 0)}


def archive_records():
    for name in ('tle_eth.json', 'tle_satchecker.json', 'tle_remaining_eth.json', 'tle_remaining_satchecker.json'):
        path = RAW/name
        data = core.read_json(path)
        if 'results' in data:
            if data['next'] is not None:
                raise ValueError('Incomplete ETH TLE archive')
            for row in data['results']:
                tle = parse_tle(*row['norad_str'].splitlines()[-2:])
                yield tle, row, path
        else:
            if data['count'] != len(data['data']):
                raise ValueError('Incomplete SatChecker TLE archive')
            for row in data['data']:
                if row['satellite_id'] != 39452 or row['data_source'] not in ('spacetrack', 'celestrak'):
                    raise ValueError('Unexpected historical TLE identity')
                tle = parse_tle(row['tle_line1'], row['tle_line2'])
                if abs((tle.epoch - Time(row['epoch'].removesuffix(' UTC'), scale='utc')).sec) > 1:
                    raise ValueError('Historical TLE epoch mismatch')
                yield tle, row, path


def extract_sp3(archive):
    with ZipFile(archive) as source:
        members = source.infolist()
        if (len(members) != 2 or sum(x.file_size for x in members) > 8*1024**2
                or source.testzip() is not None):
            raise ValueError('Invalid SP3COM archive')
        for member in members:
            name = Path(member.filename)
            if name.name != member.filename or name.stem != archive.stem:
                raise ValueError('Unexpected SP3COM archive member')
            payload = source.read(member)
            target = RAW / name
            if not target.exists():
                with target.open('xb') as output:
                    output.write(payload)
            elif target.read_bytes() != payload:
                raise ValueError('Existing SP3COM member differs from archive')
    return archive.with_suffix('.sp3')


def reference_grid(path, epoch):
    # Inspection before propagation is confined to metadata, identifiers and epoch lines.
    with path.open(encoding='ascii') as stream:
        first = stream.readline()
        headers = list(stream)
    identifiers = {line[1:4] for line in headers if line.startswith(('P', 'V'))}
    system = next(line for line in headers if line.startswith('%c')).split()
    if first[46:51].strip() != 'IGc20' or identifiers != {'L47'} or 'GPS' not in system:
        raise ValueError('Unexpected SP3COM reference identity')
    labels = []
    for line in headers:
        if line.startswith('*'):
            parts = line[1:].split()
            labels.append(datetime(*map(int, parts[:5])) + timedelta(seconds=float(parts[5])))
    epochs = gps_calendar_to_time(labels)
    header = ElementTree.parse(path.with_suffix('.HDR')).getroot()
    if header.findtext('.//File_Type') != 'SP3ACOM_2_' or header.findtext('.//File_Version') != '0203':
        raise ValueError('Unexpected SP3COM HDR product identity')
    for tag, time in [('Validity_Start', epochs[0]), ('Validity_Stop', epochs[-1]+TimeDelta(10, format='sec'))]:
        bound = Time(header.findtext('.//' + tag).removeprefix('UTC='), scale='utc')
        if abs((time - bound).sec) > 1e-6:
            raise ValueError('SP3COM GPS calendar and HDR mismatch')
    expected = epoch + TimeDelta(SECONDS, format='sec')
    seconds = (epochs - epoch).sec
    indices = np.searchsorted(seconds, SECONDS-1e-6)
    if np.any(indices >= len(seconds)) or np.max(abs((epochs[indices]-expected).sec)) > 1e-6:
        raise ValueError('Incomplete native scoring grid')
    return dict(frame='IGc20', center='CoM', satellite='L47', native_scale='GPS',
                matched_epochs=len(indices), model='ITRF2020-aligned IGc20 datum, IERS-B ITRS rotation')


def prepare():
    started = time.perf_counter()
    candidates = core.read_json(EX/'candidate_windows.json')['windows']
    paths = {key: RAW/(key+'.json') for key in ('Fobs','ap','Ap')}
    normalized = dict(solar_observed_sfu=weather('Fobs'), ap_3hour=weather('ap'), Ap_daily=weather('Ap'))
    path = RAW/'gfz_normalized.json'
    if not path.exists():
        core.dump(path, normalized)
    elif core.read_json(path) != normalized:
        raise ValueError('Existing GFZ normalization differs')
    provider = core.FrozenGfzDrivers(RAW/'gfz_normalized.json')
    records = list(archive_records())
    screening = {}
    for day, row in candidates.items():
        epoch = Time(datetime.fromisoformat(row['t0']), scale='utc')
        weather_vector = provider.at(epoch)
        eop = check_eop(epoch + TimeDelta([-1, 0, 21600, 21601], format='sec'))
        eligible = sorted((r for r in records if 0 <= (epoch-r[0].epoch).sec <= 3*86400),
                          key=lambda r: (-r[0].epoch.jd,r[1].get('date_collected',''),r[0].line1,r[0].line2))
        if not eligible:
            screening[day] = dict(status='BLOCKED_NO_TLE_IN_3D_LOOKBACK', weather=True, eop=True)
            continue
        tle, archive_row, archive_path = eligible[0]
        screening[day] = dict(status='SELECTED', weather=True, eop=True)
        break
    else:
        core.dump(EX/'screening.json',screening)
        raise ValueError('No eligible candidate')
    for key in candidates:
        screening.setdefault(key, dict(status='NOT_EVALUATED_AFTER_FIRST_PASS'))
    archive = RAW / row['assets']['SP3COM']['name']
    reference = extract_sp3(archive)
    reference_info = reference_grid(reference, epoch)
    p, v, _ = sgp4(tle, Time([epoch]))
    pg, vg = core.transform_state(p, v, Time([epoch]), 'TEME', 'GCRS')
    initial = np.r_[pg[0], vg[0]]
    tle_path = RAW/'selected.tle'
    with tle_path.open('x') as file:
        file.write(tle.line1+'\n'+tle.line2+'\n')
    files = [*paths.values(), archive_path, reference, reference.with_suffix('.HDR'), tle_path,
             core.H6, ROOT/'logs/20261020_frozen_time_data.json',
             *[RAW/r['name'] for r in row['assets'].values()]]
    core.dump(EX/'screening.json', screening)
    core.dump(EX/'experiment_config.json',dict(date=day,t0=epoch.isot, duration_s=21600, step_s=60,
        labels=LABELS,groups=dict(B0='ADMITTED',B1='BLOCKED_FRAME_REFERENCE_POINT',
                                  B2='BLOCKED_FRAME_REFERENCE_POINT',B3='ADMITTED',B4='NOT_RUN'),
        reference=str(reference.relative_to(ROOT)),reference_info=reference_info,eop=eop,
        TLE=dict(lines=[tle.line1,tle.line2],epoch=tle.epoch.isot,source=archive_path.name,
                 archive_metadata=archive_row,official_publication_utc=None),
        GCRS_si=initial.tolist(),TEME_si=np.r_[p[0],v[0]].tolist(),initial_sha256=digest(initial),
        frozen_driver=asdict(weather_vector),required_valid_centered81=81,selected_3h_slots=20,
        RK45=RK45, mass_kg=400, cd=2.2, area_m2=1, wind='zero ITRS', model='NRLMSISE-00 version=0',
        assets={str(path.relative_to(ROOT)):core.sha(path) for path in files},
        commands=['python -B scripts/run_swarm_historical_fast_orbit_v112.py '+command
                  for command in ('prepare','B0','B3')],
        dependencies={name:version(name) for name in ('numpy','scipy','astropy','pyerfa','pymsis','sgp4')},
        preparation_s=time.perf_counter()-started))
    print('FROZEN',day,epoch.isot,flush=True)


def run(method):
    started=time.perf_counter()
    config=core.read_json(EX/'experiment_config.json')
    # Reference P/V bytes are neither read nor hashed in the propagation process.
    for name, checksum in config['assets'].items():
        if name.endswith(('.sp3','.HDR')) or 'SP3ACOM' in name:
            continue
        if core.sha(ROOT/name)!=checksum:
            raise ValueError('Frozen input changed: '+name)
    epoch=Time(config['t0'],scale='utc')
    initial=np.array(config['GCRS_si'])
    if digest(initial)!=config['initial_sha256'] or config['RK45']!=RK45:
        raise ValueError('Frozen initial vector or RK45 settings changed')
    values=config['TLE']['lines']
    tle=parse_tle(*values)
    if method=='B0':
        force,frame=core.CommonForceModel(epoch,21600),core.EarthFixedFrame(epoch)
        force.earth,_,_=timed_earth(epoch,kernel())
        density=core.Msise00Provider(ConstantDrivers(MsisDrivers(**config['frozen_driver'])))
        drag=core.DragForce(frame,density,core.DragProperties(400.,1.,2.2,'V112 synthetic'))
        rhs=make_state_derivative((force,drag))
        grid=np.array([0.,60.,120.])
        trials=[solver(rhs,initial[:3],initial[3:],(0.,120.),grid,**RK45)
                for solver in (core.propagate,core.dop853_segment)]
        delta=np.max(np.linalg.norm(trials[0].states[:,:3]-trials[1].states[:,:3],axis=1))
        core.dump(EX/'numerical_preflight.json',dict(max_position_delta_m=float(delta),
                   threshold_m=.02,rhs=[a.statistics['nfev'] for a in trials],passed=bool(delta<=.02)))
        if delta>.02:
            raise ValueError('120-second independent comparison failed')
    core.dump(EX/f'{method}_execution_once.json',dict(config_sha256=core.sha(EX/'experiment_config.json'),
               initial_sha256=digest(initial),no_retry=True))
    prep=time.perf_counter()-started
    core.RAW=RAW
    if method=='B0':
        def measured(*args, **kwargs):
            tick=time.perf_counter()
            result=core.propagate(*args, **kwargs)
            stats['integration_s']=time.perf_counter()-tick
            return result

        stats={}
        core.run_arc(method,'full',measured,RK45,epoch,initial,force,frame,
                     lambda name,log:density,21600)
        receipt=dict(core.read_json(RAW/'full_B0.json'), **stats)
    else:
        times=epoch+TimeDelta(SECONDS,format='sec')
        tick=time.perf_counter()
        p,v,_=sgp4(tle,times)
        sgp4_s=time.perf_counter()-tick
        p,v=core.transform_state(p,v,times,'TEME','GCRS')
        states=np.column_stack((p,v))
        np.testing.assert_allclose(states[0],initial,rtol=0,atol=1e-8)
        path=RAW/'full_B3.npz'
        with path.open('xb') as out:
            np.savez_compressed(out,seconds=SECONDS,states=states)
        receipt=dict(wall_s=time.perf_counter()-tick,sgp4_only_s=sgp4_s,nfev=0,
                     successful_rhs_density_queries=0,trajectory_SHA256=core.sha(path),
                     peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    core.dump(EX/f'{method}_run.json',dict(receipt,worker_wall_s=time.perf_counter()-started,
                  method_preparation_s=prep,initial_sha256=digest(initial),
                  output_density_queries=361 if method=='B0' else 0))
    print('PASS',method,flush=True)


if __name__ == '__main__':
    core.configure_time_data()
    command, = sys.argv[1:]
    if command == 'prepare':
        prepare()
    elif command in ('B0','B3'):
        run(command)
    else:
        raise SystemExit('Use prepare, B0 or B3')
