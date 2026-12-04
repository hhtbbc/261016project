"""Read only the two exposed result sets and metadata of three preregistered candidates."""
import csv
import hashlib
import json
from pathlib import Path

import cdflib
import numpy as np
from astropy.time import Time, TimeDelta

from atmosphere.msis_density_provider import FrozenGfzDrivers
from evaluation.orbit_data import load_sp3_reference
from orbit.frames import configure_time_data, transform_state
from orbit.sgp4_baseline import read_archive, parse_tle

ROOT = Path(__file__).resolve().parents[1]
TAG = 'multidate_window_preregistration_v93'
EX, OUT = (ROOT / folder / TAG for folder in ('experiments', 'results'))
METHODS = 'BCDEF'
CANDIDATES = ('2023-03-23', '2023-03-21', '2023-03-22')
WINDOWS = {'prefix_1h': (None, 1), 'prefix_3h': (None, 3), 'prefix_6h': (None, 6),
           'segment_0_1h': (0, 1), 'segment_1_3h': (1, 3), 'segment_3_6h': (3, 6)}


def read(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def write(path, rows):
    with path.open('x', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def load(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else hashlib.sha256(handle.read()).hexdigest()


def rms(values):
    return float(np.sqrt(np.mean(values**2)))


def density_stats(p, y):
    if not len(y):
        return dict.fromkeys(('RMSE','relative_RMS','log_RMS','MAE','bias','relative_P95','max_abs'))
    e = p - y
    return dict(RMSE=rms(e), relative_RMS=rms(e/y), log_RMS=rms(np.log(p/y)),
                MAE=float(np.mean(abs(e))), bias=float(np.mean(e)),
                relative_P95=float(np.quantile(abs(e/y), .95)), max_abs=float(np.max(abs(e))))


def window_mask(hours, bounds):
    lo, hi = bounds
    return (hours <= hi) if lo is None else (hours > lo) & (hours <= hi)


def verify_values(actual, saved, keys, atol):
    for key in keys:
        np.testing.assert_allclose(actual[key], float(saved[key]), rtol=1e-11, atol=atol, err_msg=key)


def audit_date(version, day, sp3):
    tag = f'end_to_end_orbit_prediction_v{version}'
    prior, results = (ROOT/folder/tag for folder in ('experiments', 'results'))
    receipt = load(prior/'frozen_calibration_parameters.json')
    manifest = {row['path']:row['sha256'] for row in read(prior/'source_asset_manifest.csv')}
    start = load(prior/'experiment_time_window.json')['start_UTC']
    cutoff = np.datetime64(start,'ns')
    ledger = read(prior/'data_access_ledger.csv')
    assert [(x['date'],x['stage'],x['first_record'],x['last_record']) for x in ledger] == [
        (day,'history','120','839'),(day,'evaluation','840','1559')]
    hist = results/'observation_calibration_history.csv'
    assert digest(hist) == receipt['calibration_csv_SHA256']
    history = read(hist)
    density_path = results/'density_timeseries.csv'
    density = read(density_path)
    time_grid = np.array([np.datetime64(x['UTC'],'ns') for x in density])
    np.testing.assert_array_equal(time_grid,
        np.datetime64(day+'T07:00:00','ns')+np.arange(720)*np.timedelta64(30,'s'))
    assert [int(x['id']) for x in density] == list(range(840,1560))
    elapsed = (time_grid-cutoff)/np.timedelta64(1,'h')
    values = {m:np.array([float(x[m+'_kg_m3']) for x in density]) for m in METHODS}
    for corrected, source in ('DC','FE'):
        chosen = [x for x in history if x['method']==corrected and x['used']=='True']
        fit = receipt['coefficients'][corrected]
        assert [int(x['id']) for x in chosen] == fit['selected_record_ids']
        assert all(x['quality_flag']=='0' and np.datetime64(x['UTC'],'ns')<cutoff for x in chosen)
        # Numerical verification uses historical pairs exclusively.
        differences = [np.log(float(x['observed_kg_m3']))-np.log(float(x['background_kg_m3'])) for x in chosen]
        np.testing.assert_allclose(np.exp(.5*np.median(differences)),fit['applied_multiplier'],rtol=1e-14)
        np.testing.assert_array_equal(values[source]*fit['applied_multiplier'],values[corrected])
    obs = np.array([float(x['observed_kg_m3']) for x in density])
    quality = np.array([x['quality_valid']=='True' for x in density])
    assert np.isfinite(obs[quality]).all() and (obs[quality]>0).all()
    own = {m:quality & np.isfinite(values[m]) & (values[m]>0) for m in METHODS}
    common = np.logical_and.reduce(list(own.values()))
    np.testing.assert_array_equal(common,[x['common']=='True' for x in density])
    saved_density = {(r['method'],r['window'],r['mask']):r for r in read(results/'density_comparison_metrics.csv')}
    drows = []
    for method in METHODS:
        for window,bounds in WINDOWS.items():
            interval = window_mask(elapsed,bounds)
            eligible = int((interval & quality).sum())
            for mask_name,valid in [('own',own[method]),('common',common)]:
                mask = interval & valid
                n = int(mask.sum())
                row = dict(date=day,method=method,window=window,mask=mask_name,n=n,
                           eligible=eligible,coverage=n/eligible if eligible else None,
                           **density_stats(values[method][mask],obs[mask]))
                old = saved_density[method,window,mask_name]
                assert int(old['n'])==n and int(old['eligible'])==eligible
                verify_values(row,old,['coverage','RMSE','relative_RMS','log_RMS','MAE','bias','relative_P95','max_abs'],1e-24)
                drows.append(row)

    assert digest(sp3)==manifest[str(sp3.relative_to(ROOT))]
    orbit = load_sp3_reference([sp3])
    seconds = np.arange(361)*60
    ref = orbit.take_exact(Time(start,scale='utc')+TimeDelta(seconds,format='sec'))
    p,v = transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    radial = p / np.linalg.norm(p,axis=1)[:,None]
    normal = np.cross(p,v)
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    along = np.cross(normal,radial)
    orows = []
    published = read(results/'orbit_residual_timeseries.csv')
    saved_orbit = {x['method']:x for x in read(results/'orbit_error_metrics.csv')}
    initial_sha = load(prior/'common_initial_state_receipt.json')['initial_vector_SHA256']
    audited = [density_path,hist,results/'orbit_residual_timeseries.csv',sp3]
    for method in METHODS:
        path = ROOT/'data/raw'/tag/f'{method}_trajectory_local.npz'
        audited.append(path)
        with np.load(path,allow_pickle=False) as track:
            state = track['states']
            np.testing.assert_array_equal(track['seconds'],seconds)
        assert hashlib.sha256(state[0].astype('<f8').tobytes()).hexdigest()==initial_sha
        delta = state[:,:3]-p
        errors = {'position_m':np.linalg.norm(delta,axis=1),'velocity_m_s':np.linalg.norm(state[:,3:]-v,axis=1)}
        for name,basis in zip('RAC',(radial,along,normal)):
            errors[name+'_m']=(delta*basis).sum(axis=1)
        saved = [x for x in published if x['method']==method]
        np.testing.assert_array_equal([int(x['seconds']) for x in saved],seconds)
        for key,array in errors.items():
            np.testing.assert_allclose(array,[float(x[key]) for x in saved],rtol=1e-12,atol=2e-9)
        previous = 0
        for window,bounds in WINDOWS.items():
            keep = window_mask(seconds/3600,bounds)
            last = errors['position_m'][keep][-1]
            row = dict(date=day,method=method,window=window,n=int(keep.sum()),
                       endpoint_growth_from_previous_horizon_m=last-previous if bounds[0] is None else None)
            for key,array in errors.items():
                row[key+'_RMS'] = rms(array[keep])
                row[key+'_endpoint'] = float(array[keep][-1])
            if bounds[0] is None:
                previous = last
            if window=='prefix_6h':
                verify_values(dict(RMS_m=row['position_m_RMS'],terminal_m=last,
                                   velocity_RMS_m_s=row['velocity_m_s_RMS']),saved_orbit[method],
                              ['RMS_m','terminal_m','velocity_RMS_m_s'],2e-9)
            orows.append(row)
    return drows,orows,{str(p.relative_to(ROOT)):digest(p) for p in audited}


def tle_inventory():
    files = sorted((ROOT/'data/raw/orbits/tle').glob('*.tle'))
    archive = ROOT/'data/raw/meeting_sources/swarm_A_tle_202303.txt'
    records = [(r,archive) for r in read_archive(archive)]
    for path in files:
        lines = path.read_text().splitlines()
        records.extend((parse_tle(a,b),path) for a,b in zip(lines,lines[1:])
                       if a.startswith('1 39452') and b.startswith('2 39452'))
    return records


def candidate(day, records):
    if day not in CANDIDATES:
        raise ValueError('Candidate date outside the metadata-only allowlist')
    token = day.replace('-','')
    sp3, = (ROOT/'data/raw/orbits/swarm_a/extracted').glob(f'*_{token}T235942_0203.sp3')
    cdf, = (ROOT/'data/raw/swarm_drag/extracted').glob(f'*_{token}T000000_{token}T235930_0301.cdf')
    orbit = load_sp3_reference([sp3])
    pivot = Time(day+'T07:00:00',scale='utc')
    start = orbit.times[orbit.times<pivot][-1]
    end = start + TimeDelta(21600,format='sec')
    orbit.take_exact(start+TimeDelta(np.arange(361)*60,format='sec'))
    cutoff = np.datetime64(start.isot,'ns')
    with cdflib.CDF(cdf) as data:
        ts = cdflib.cdfepoch.to_datetime(data.varget('time'))
        flags = data.varget('validity_flag')
        unit = data.varattsget('density')['UNITS']
    assert unit=='kg/m3' and len(ts)==2880
    np.testing.assert_array_equal(ts,np.datetime64(day,'ns')+np.arange(2880)*np.timedelta64(30,'s'))
    past = (ts>=np.datetime64(day+'T01:00')) & (ts<cutoff)
    future = (ts>=cutoff) & (ts<=np.datetime64(end.isot,'ns'))
    driver_file = ROOT/'configs/nrlmsis2023_gfz_frozen.json'
    drivers = FrozenGfzDrivers(driver_file)
    driver_status, bins = 'PASS_HINDCAST', []
    try:
        solar = load(driver_file)['source_quality']
        assert solar['ap']==solar['Ap']=='def'
        for h in (6,9,12):
            d = drivers.at(Time(f'{day}T{h:02}:00:00',scale='utc'))
            bins.append(dict(hour=h,Fobs_previous=d.f107_previous_day,Fobs_81d=d.f107a_centered81,Ap=d.ap))
    except ValueError as exc:
        driver_status = f'BLOCKED: {exc}'
    options = [(r,p) for r,p in records if r.epoch.isot[:10]==day and r.epoch<start]
    tle,tle_path = max(options,key=lambda x:x[0].epoch.jd) if options else (None,None)
    frames = []
    for folder in ('fourcastden_multidate_v1','fourcastden_four_model_multidate_v1'):
        for path in sorted((ROOT/'data/raw'/folder).glob(day.replace('-','_')+'_*.npz')):
            with np.load(path,allow_pickle=False) as frame:
                variables = sorted(frame.files)
            frames.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(path),variables=variables))
    direct_path = ROOT/f'data/processed/fourcastden_four_model_multidate_v1/{day}_Direct.npz'
    direct_count = 0
    direct_sha = None
    if direct_path.is_file():
        prior = ROOT/'experiments/fourcastden_four_model_multidate_v1'
        runtime = load(prior/f'{day}_Direct_runtime.json')
        direct_sha = digest(direct_path)
        assert direct_sha==runtime['result_sha256']
        direct_count = runtime['formal_forwards']
        assert load(prior/'preflight.json')['t0_hour_UTC']==1
    row = dict(date=day,role='C_INCOMPLETE_EXPOSED_HISTORICAL_DEVELOPMENT',start_UTC=start.isot,end_UTC=end.isot,
        history_first_UTC=str(ts[past][0]),history_last_UTC=str(ts[past][-1]),
        evaluation_first_UTC=str(ts[future][0]),evaluation_last_UTC=str(ts[future][-1]),
        SP3=str(sp3.relative_to(ROOT)),SP3_SHA256=digest(sp3),HDR_SHA256=digest(sp3.with_suffix('.HDR')),
        SP3_version_time_frame_sat='d/V GPS IGS20 L47',SP3_native_records=orbit.times.size,exact_output_epochs=361,
        DNSAPOD=str(cdf.relative_to(ROOT)),DNSAPOD_SHA256=digest(cdf),density_unit=unit,
        history_records=int(past.sum()),history_flag0=int((past & (flags==0)).sum()),
        evaluation_records=int(future.sum()),evaluation_flag0=int((future & (flags==0)).sum()),
        effective_density_samples='NOT_EVALUATED',TIE_GCM_UTC='00–03 hourly author DEN/ZG' if frames else 'NO_QUALIFYING_HOURLY_DEN_ZG',
        Direct_UTC='01–03; 2 saved forwards' if direct_count else 'NONE',Direct_SHA256=direct_sha,
        GFZ=driver_status,GFZ_SHA256=drivers.sha256,TLE_epoch_UTC=tle.epoch.isot if tle else 'N/A',
        TLE_file=str(tle_path.relative_to(ROOT)) if tle_path else None,TLE_SHA256=digest(tle_path) if tle_path else None,
        TLE_publication='UNVERIFIED' if tle else 'N/A',height='MAP_A_PROVISIONAL; EXTERNAL_DATUM_UNVERIFIED',
        admission='BLOCKED',blockers='Author DEN/ZG/TLBC and Direct lack required 01–13 UTC coverage; along-track density domain untested')
    return row,dict(author_frame_inventory=frames,GFZ_bins=bins,TLE_NORAD=39452 if tle else None)


def effects(density,orbit):
    lookup = {(x['date'],x['method'],x['window']):x for x in orbit}
    dmap = {(x['date'],x['method'],x['window']):x for x in density if x['mask']=='common'}
    out = []
    for day,method,window in dmap:
        if method not in 'DF':
            continue
        raw = 'C' if method=='D' else 'E'
        a,b = (dmap[day,m,window] for m in (raw,method))
        c,d = (lookup[day,m,window] for m in (raw,method))
        row = dict(date=day,pair=raw+'→'+method,window=window,n_density=a['n'],n_orbit=c['n'])
        for name,x,y in [('density_RMSE',a['RMSE'],b['RMSE']),('orbit_RMS',c['position_m_RMS'],d['position_m_RMS']),
                         ('orbit_endpoint',c['position_m_endpoint'],d['position_m_endpoint']),
                         ('along_track_RMS',c['A_m_RMS'],d['A_m_RMS'])]:
            row[name+'_delta'] = y-x
            row[name+'_improvement_pct'] = 100*(x-y)/x if x else None
        row['directions_agree'] = bool(np.sign(row['density_RMSE_delta'])==np.sign(row['orbit_RMS_delta']))
        out.append(row)
    return out


def main():
    for folder in (EX, OUT):
        if folder.resolve()!=folder or not folder.is_dir():
            raise ValueError('Output must be a fresh project-local directory')
    configure_time_data()
    density,orbit,checked = [],[],{}
    for version,day in [(91,'2023-01-04'),(92,'2023-03-24')]:
        sp3, = (ROOT/'data/raw/swarm_coordinate_orbit_readiness_v1/extracted').glob(
            f"*_{day.replace('-','')}T235942_0203.sp3")
        d,o,verified = audit_date(version,day,sp3)
        density.extend(d)
        orbit.extend(o)
        checked.update(verified)
    records = tle_inventory()
    rows,details = zip(*(candidate(day,records) for day in CANDIDATES))
    write(OUT/'density_by_window.csv',density)
    write(OUT/'orbit_by_window.csv',orbit)
    write(OUT/'calibration_effects.csv',effects(density,orbit))
    write(EX/'candidate_windows.csv',rows)
    for name, payload in [
        ('candidate_asset_details',dict(zip(CANDIDATES,details))),
        ('independent_verification',dict(status='PASS',density_rows=len(density),orbit_rows=len(orbit),
                                        state_tracks=10,original_artifact_SHA256=checked,
                                        candidate_density_arrays_read=0,protected_arrays_read=0)),
    ]:
        with (EX/f'{name}.json').open('x') as handle:
            json.dump(payload,handle,indent=2,ensure_ascii=False,allow_nan=False)
            handle.write('\n')
    print(f'PASS: {len(density)} density rows, {len(orbit)} orbit rows, {len(rows)} metadata-only candidates')


if __name__=='__main__':
    main()
