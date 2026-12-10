"""Isolated V96 six-hour primary comparison and Jan04 historical replication."""
import argparse
import csv
import hashlib
import time
import traceback

import astropy.units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time, TimeDelta
import cdflib
import numpy as np

import run_swarm_density_orbit_replay_v95 as prior
from evaluation.swarm_density_comparison import quality_mask

ROOT=prior.ROOT
TAG='swarm_density_orbit_replay_v96'
EX,RES,RAW=(ROOT/folder/TAG for folder in ('experiments','results','data/raw'))
MARCH='2023-03-24'
JAN='2023-01-04'
DURATION=21600
PRIMARY=('E3','E1R','E1')
REPEAT=('E3','E1R')
PAIR_NAMES=('E1R-E3','E1-E3')
V95_RAW=prior.RAW
V95_EX=prior.EX


def read_manifest(path):
    with path.open(newline='') as file:
        return {row['path']:row['sha256'] for row in csv.DictReader(file)}


def verify(path,expected):
    if not path.resolve().is_relative_to(ROOT) or prior.sha(path)!=expected:
        raise ValueError(f'Asset identity mismatch: {path.name}')


def admission(short):
    pairs=short['pairs']
    for name in PAIR_NAMES:
        pair=pairs[name]
        if not pair['pass_gate'] or pair['difference_m']>.01*pair['response_m']:
            raise ValueError(f'Failed primary short-arc gate: {name}')
    if any(short['single_max_difference_m'][m]>.02 for m in PRIMARY):
        raise ValueError('Failed single-arc short gate')
    secondary=pairs['E1-E1R']
    return dict(primary={name:pairs[name] for name in PAIR_NAMES},
        secondary=dict(secondary,status='SECONDARY_NUMERICALLY_UNRESOLVED',
            relative_percent=100*secondary['difference_m']/secondary['response_m']),
        original_V95_overall_pass=short['passed'],short_arcs_reused=True,
        numerical_pair_fraction=.01,single_max_m=.02,
        second_date_scope='same-method conditional replication; March numerical evidence is not date-specific to January')


def jan_assets():
    v91=ROOT/'experiments/end_to_end_orbit_prediction_v91'
    manifest=read_manifest(v91/'source_asset_manifest.csv')
    sp3=next(ROOT/r for r in manifest if r.endswith('20230104T235942_0203.sp3'))
    cdf=next(ROOT/r for r in manifest if r.endswith('20230104T235930_0301.cdf'))
    driver=v91/'msis_driver_frozen.json'
    for path in (sp3,sp3.with_suffix('.HDR'),cdf):
        verify(path,manifest[str(path.relative_to(ROOT))])
    return sp3,cdf,driver


def jan_nodes(cdf,epoch,msis):
    lower=np.datetime64('2023-01-04T06:59:30','ns')
    with cdflib.CDF(cdf) as data:
        utc=cdflib.cdfepoch.to_datetime(data.varget('time'))
        if data.varattsget('density')['UNITS']!='kg/m3':
            raise ValueError('DNSAPOD density unit mismatch')
        first=int(np.searchsorted(utc,lower))
        last=first+721
        times=utc[first:last+1]
        np.testing.assert_array_equal(times,lower+np.arange(722)*np.timedelta64(30,'s'))
        col={k:data.varget(k,startrec=first,endrec=last) for k in
             ('latitude','longitude','altitude','density','validity_flag')}
    obs=col['density']
    valid,_=quality_mask(obs,col['validity_flag'])
    if not valid.all():
        raise ValueError('January has invalid replay nodes')
    time_grid=Time(times,scale='utc')
    location=EarthLocation.from_geodetic(col['longitude']*u.deg,col['latitude']*u.deg,
                                        col['altitude']*u.m,ellipsoid='GRS80')
    lon,lat,alt=location.to_geodetic('WGS84')
    position=np.column_stack([x.to_value(u.m) for x in location.geocentric])
    model=np.array([value.rho_kg_m3 for value in
                    msis.query_batch(time_grid,lon.deg,lat.deg,alt.to_value(u.m))])
    return dict(utc=time_grid.utc.isot,seconds=(time_grid-epoch).sec,obs=obs,msise00=model,
                valid=valid,ids=np.arange(first,last+1),position_itrs_m=position)


def run_date(date, methods, solver, options, phase):
    march=date==MARCH
    root=RAW/date
    root.mkdir(exist_ok=True)
    if root.resolve()!=root:
        raise ValueError('Raw results directory escapes project')
    epoch=Time(date+'T06:59:52',scale='utc')
    sp3,cdf,driver=(prior.SP3,prior.CDF,prior.GFZ) if march else jan_assets()
    msis=prior.Msise00Provider(prior.FrozenGfzDrivers(driver))
    if march:
        source=V95_RAW/'density_nodes.npz'
        with np.load(source,allow_pickle=False) as data:
            nodes={key:data[key] for key in data.files}
    else:
        source=root/'density_nodes.npz'
        if source.exists():
            with np.load(source,allow_pickle=False) as data:
                nodes={key:data[key] for key in data.files}
        else:
            nodes=jan_nodes(cdf,epoch,msis)
            with source.open('xb') as handle:
                np.savez_compressed(handle,**nodes)
    grid=Time(nodes['utc'],scale='utc')
    np.testing.assert_allclose((grid-epoch).sec,nodes['seconds'],atol=1e-7,rtol=0)
    orbit=prior.load_sp3_reference([sp3])
    reference=orbit.take_exact(epoch+TimeDelta(np.arange(0,DURATION+1,60),format='sec'))
    p,v=prior.transform_state(reference.positions_m[:1],reference.velocities_m_s[:1],reference.times[:1],'ITRS','GCRS')
    initial=np.r_[p[0],v[0]]
    digest=hashlib.sha256(initial.astype('<f8').tobytes()).hexdigest()
    historical=prior.read_json(ROOT/'experiments'/f'end_to_end_orbit_prediction_v{92 if march else 91}'/
                              'common_initial_state_receipt.json')
    if digest!=historical['initial_vector_SHA256']:
        raise ValueError('Initial state differs from historical native SP3 initialization')

    def replay(name,log):
        if name=='E1':
            return msis
        return prior.AlongTrackDensityReplay(epoch,grid,nodes['obs' if name=='E3' else 'msise00'],
                                              nodes['valid'],nodes['ids'],log)
    for name in REPEAT:
        replay(name,None).validate_span(0,DURATION)
    if phase=='full':
        prior.dump(EX/f'{date}_inputs.json',dict(epoch=epoch.isot,sp3=str(sp3.relative_to(ROOT)),
            sp3_sha256=prior.sha(sp3),hdr_sha256=prior.sha(sp3.with_suffix('.HDR')),
            CDF=str(cdf.relative_to(ROOT)),CDF_sha256=prior.sha(cdf),driver=str(driver.relative_to(ROOT)),
            driver_sha256=prior.sha(driver),nodes=str(source.relative_to(ROOT)),nodes_SHA256=prior.sha(source),
            records=len(grid),valid_records=int(nodes['valid'].sum()),output_epochs=len(reference.times),
            common_initial_vector=initial.tolist(),initial_SHA256=digest))
    force,frame=prior.CommonForceModel(epoch,DURATION),prior.EarthFixedFrame(epoch)
    original=prior.RAW
    prior.RAW=root
    try:
        for name in methods:
            print('BEGIN',date,phase,name,flush=True)
            prior.run_arc(name,phase,solver,options,epoch,initial,force,frame,replay,DURATION)
    finally:
        prior.RAW=original


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--long-dop853',action='store_true')
    args=parser.parse_args()
    started=time.perf_counter()
    for path in (EX,RES,RAW):
        if not path.is_dir() or path.resolve()!=path:
            raise ValueError('Require fresh project-local experiment directories')
    prior.dump(EX/'execution_once.json',dict(no_retry=True,primary_date=MARCH,replication_date=JAN,long_dop853=args.long_dop853))
    statuses={}
    try:
        prior.configure_time_data()
        short=V95_EX/'numerical_validation.json'
        config=prior.read_json(V95_EX/'experiment_config.json')
        gate=admission(prior.read_json(short))
        prior.dump(EX/'experiment_config.json',dict(labels=prior.LABELS,duration_s=DURATION,output_step_s=60,
            methods=PRIMARY,replication_methods=REPEAT,primary_date=MARCH,replication_date=JAN,
            RK45=config['rk45'],DOP853=config['DOP853'],aero=config['aero'],V95=gate,V95_gate_SHA256=prior.sha(short),
            E0='V95 600 s only; no six-hour E0 exists; not rerun'))
        for path,expected in prior.APPROVED.items():
            verify(path,expected)
        run_date(MARCH,PRIMARY,prior.propagate,config['rk45'],'full')
        statuses[MARCH]='COMPLETE'
        try:
            run_date(JAN,REPEAT,prior.propagate,config['rk45'],'full')
            statuses[JAN]='COMPLETE'
        except FileNotFoundError as exc:
            statuses[JAN]='SECOND_DATE_NOT_AVAILABLE'
            prior.dump(EX/'second_date_unavailable.json',dict(reason=str(exc)))
        if args.long_dop853:
            run_date(MARCH,REPEAT,prior.dop853_segment,config['DOP853'],'dop853')
            statuses['March_DOP853']='COMPLETE'
    except BaseException:
        prior.dump(EX/'failure.json',dict(traceback=traceback.format_exc(),no_retry=True))
        raise
    finally:
        prior.dump(EX/'run_summary.json',dict(statuses=statuses,wall_s=time.perf_counter()-started))


if __name__=='__main__':
    main()
