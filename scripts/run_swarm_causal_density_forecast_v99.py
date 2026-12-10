"""Freeze predictions before any future density values are evaluated."""
import hashlib
import json
import time

import astropy.units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time, TimeDelta
import cdflib
import numpy as np
from sgp4.api import Satrec, WGS72

import run_swarm_sgp4_rk45_comparison_v98 as v98
from run_real_development_v57 import bounded_density
from atmosphere.swarm_causal_density_forecast import LIMITS, METHODS, PhaseForecast
from orbit.sgp4_baseline import parse_tle, propagate

TAG = 'swarm_causal_density_forecast_v99'
ROOT = v98.ROOT
EX, RES = (ROOT / folder / TAG for folder in ('experiments', 'results'))
DATES = (v98.v96.MARCH, v98.v96.JAN)
T0 = 25192
TARGET = np.r_[0, np.arange(8, 21600, 30), 21600]


def read_window(cdf, path, date, start, stop):
    if cdf.varattsget('time').get('FORMAT') != 'CDF Epoch (UTC time system)':
        raise ValueError('Expected UTC CDF EPOCH')
    time_grid = cdflib.cdfepoch.to_datetime(cdf.varget('time', startrec=start, endrec=stop-1))
    expected = np.datetime64(date, 's') + np.arange(start, stop)*np.timedelta64(30, 's')
    np.testing.assert_array_equal(time_grid, expected)
    with path.open('rb', buffering=0) as handle:
        density, reads = bounded_density(cdf, handle, start, stop, (start, stop))
    return density, reads


def history(date, path):
    first, stop = (T0-10800+29)//30, (T0+29)//30
    if not (first*30 >= T0-10800 and (stop-1)*30 < T0):
        raise ValueError('History crosses cutoff')
    with cdflib.CDF(path) as cdf:
        density, reads = read_window(cdf, path, date, first, stop)
        columns = {}
        for name, units in [('latitude', 'deg'), ('longitude', 'deg'), ('altitude', 'm'),
                            ('local_solar_time', 'h'), ('validity_flag', None)]:
            if units and cdf.varattsget(name).get('UNITS') != units:
                raise ValueError(f'Unexpected unit for {name}')
            columns[name] = cdf.varget(name, startrec=first, endrec=stop-1)
    latitude, longitude, height = (columns[k] for k in ('latitude', 'longitude', 'altitude'))
    site = EarthLocation.from_geodetic(longitude*u.deg, latitude*u.deg, height*u.m, ellipsoid='GRS80')
    lon, lat, alt = site.to_geodetic('WGS84')
    coords = np.column_stack((lat.deg, lon.deg, alt.to_value(u.m), columns['local_solar_time']))
    indices = np.arange(first, stop)
    flags = columns['validity_flag']
    return indices, density, flags, coords, reads


def run_date(date):
    started = time.perf_counter()
    meta = v98.prior.read_json(v98.v96.EX / f'{date}_inputs.json')
    path = ROOT / meta['CDF']
    indices, density, flags, coords, reads = history(date, path)
    initial = v98.prior.read_json(v98.EX / f'{date}_initial.json')
    tle_path = v98.RAW/date/'selected.tle'
    v98.v96.verify(tle_path, initial['tle_SHA256'])
    tle = parse_tle(*tle_path.read_text().splitlines())
    epoch = Time(initial['t0_utc'], scale='utc')
    if not tle.epoch < epoch or epoch.isot != date+'T06:59:52.000':
        raise ValueError('Invalid forecast cutoff or TLE epoch')
    times = epoch + TimeDelta(TARGET, format='sec')
    position, velocity, _ = propagate(tle, times)
    np.testing.assert_allclose(np.r_[position[0], velocity[0]], initial['TEME_si'], atol=1e-8, rtol=0)
    itrs, _ = v98.prior.transform_state(position, velocity, times, 'TEME', 'ITRS')
    lon, lat, alt = EarthLocation.from_geocentric(*itrs.T, unit=u.m).to_geodetic('WGS84')
    # Engineering mean solar-time approximation, checked against historical LST.
    positions = np.column_stack((lat.deg, lon.deg, alt.to_value(u.m),
                                 ((T0+TARGET)/3600 + lon.deg/15) % 24))
    period = 2*np.pi / Satrec.twoline2rv(tle.line1, tle.line2, WGS72).no_kozai * 60
    model = PhaseForecast(indices*30-T0, density, coords, flags, indices, period)
    rows = []
    queried = time.perf_counter()
    for seconds, coordinate in zip(TARGET, positions):
        predicted, audit = model.query(float(seconds), coordinate)
        rows.append(dict(seconds=int(seconds), target_coordinates=json.dumps(coordinate.tolist()),
                         **dict(zip(METHODS, predicted)), match=json.dumps(audit, allow_nan=False)))
    elapsed = time.perf_counter() - queried
    output = RES / f'{date}_frozen_predictions.csv'
    v98.prior.table(output, rows)
    full_cover = {m: all(np.isfinite(row[m]) for row in rows) for m in METHODS}
    v98.prior.dump(EX / f'{date}_freeze.json', dict(date=date, cutoff=epoch.isot,
        CDF=meta['CDF'], expected_CDF_SHA256=meta['CDF_sha256'], full_CDF_hash_phase='evaluation only',
        history_index_bounds=[int(indices[0]), int(indices[-1]+1)],
        history_first_utc=(np.datetime64(date, 's')+np.timedelta64(int(indices[0]*30),'s')).item().isoformat(),
        history_last_utc=(np.datetime64(date, 's')+np.timedelta64(int(indices[-1]*30),'s')).item().isoformat(),
        history_valid=int(np.sum((flags == 0) & np.isfinite(density) & (density > 0) & (density < 9e32))),
        historical_density_byte_reads=reads, history_density_SHA256=hashlib.sha256(density.tobytes()).hexdigest(),
        history_metadata_SHA256=hashlib.sha256(np.column_stack((indices, flags, coords)).astype('<f8').tobytes()).hexdigest(),
        prediction_SHA256=v98.prior.sha(output), predictor_SHA256=v98.prior.sha(ROOT/'src/atmosphere/swarm_causal_density_forecast.py'),
        initial_SHA256=initial['initial_SHA256'], TLE_SHA256=initial['tle_SHA256'], period_s=period,
        limits=LIMITS.tolist(), initial_position_verified=True, samples=len(rows),
        full_probe_coverage=full_cover, query_elapsed_s=elapsed, generation_elapsed_s=time.perf_counter()-started))


if __name__ == '__main__':
    v98.prior.configure_time_data()
    for day in DATES:
        run_date(day)
