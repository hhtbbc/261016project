"""Audit dated ILRS UNE records and reconstruct static station axis intersections."""
import csv
from datetime import datetime, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
V88 = ROOT / 'experiments/thermosphere_slr_reference_chain_v88'
V89 = ROOT / 'experiments/thermosphere_slr_ilrs_eccentricity_v89'
RAW = ROOT / 'data/raw/slr_ilrs_eccentricity_v89/slrecc.260527.ILRS.une.snx'
SOURCE = 'https://ilrs.cddis.eosdis.nasa.gov/docs/2026/slrecc.260527.ILRS.une.snx'
DATES = ('2021-06-21', '2022-06-21')
LOGS = dict(zip(('7090', '7105', '7110', '7840', '1893', '7841', '7824', '1873'),
                ('yarl_20260209', 'godl_20250116', 'monl_20260312', 'herl_20250107',
                 'ktzl_20110802', 'pot3_20240423', 'sfel_20251003', 'siml_20160322')))


def read_csv(stem):
    with (V88 / f'{stem}.csv').open(newline='') as stream:
        return list(csv.DictReader(stream))


def write_csv(stem, rows):
    with (V89 / f'{stem}.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def write_json(stem, data):
    (V89 / f'{stem}.json').write_text(json.dumps(data, indent=2) + '\n')


def epoch(value):
    if value == '00:000:00000':
        return None
    yy, day, sec = map(int, value.split(':'))
    year = 1900 + yy if yy >= 50 else 2000 + yy
    result = datetime(year, 1, 1) + timedelta(days=day - 1, seconds=sec)
    if result.year != year or not 0 <= sec < 86400:
        raise ValueError(value)
    return result


def blocks(lines):
    result = {}
    name = None
    for number, line in enumerate(lines, 1):
        if line.startswith('+'):
            assert name is None
            name = line[1:].strip()
            assert name not in result
            result[name] = []
        elif line.startswith('-'):
            assert name == line[1:].strip()
            name = None
        elif name:
            result[name].append((number, line))
    assert name is None
    return result


def covers(start, end, first, last):
    return (epoch(start) is None or epoch(start) <= first) and (
        epoch(end) is None or epoch(end) >= last
    )


def basis(x, y, z):
    # Convert to geodetic latitude by fixed-point iteration on the WGS84 ellipsoid.
    a = 6378137.0
    e2 = (1 / 298.257223563) * (2 - 1 / 298.257223563)
    horizontal = math.hypot(x, y)
    lon = math.atan2(y, x)
    lat = math.atan2(z, horizontal * (1 - e2))
    for _ in range(10):
        radius = a / math.sqrt(1 - e2 * math.sin(lat)**2)
        lat = math.atan2(z + e2 * radius * math.sin(lat), horizontal)
    s, c, t, d = math.sin(lat), math.cos(lat), math.sin(lon), math.cos(lon)
    return lat, lon, [(c*d, c*t, s), (-s*d, -s*t, c), (-t, d, 0)]


def dot(left, right):
    return math.fsum(a*b for a, b in zip(left, right))


def main():
    for path in (V89, RAW):
        assert path.resolve().is_relative_to(ROOT)
    data = RAW.read_bytes()
    lines = data.decode('utf-8-sig', errors='strict').splitlines()
    assert lines[0].startswith('%=SNX 2.02 ') and lines[-1] == '%ENDSNX'
    parsed = blocks(lines)
    sites = {}
    for number, line in parsed['SITE/ID']:
        if line.startswith(' '):
            site, point, domes, technique = line.split()[:4]
            sod = line.split()[-1]
            assert re.fullmatch(r'\d{8}', sod) and sod.startswith(site)
            if sod in sites:
                assert sites[sod][:4] == (site, point, domes, technique)
                continue
            sites[sod] = site, point, domes, technique, number
    stations = read_csv("station_system_reference_point_admission_v88")
    target_sods = {row["CRD_SOD"] for row in stations}
    offsets = {}
    for number, line in parsed['SITE/ECCENTRICITY']:
        if line.startswith(' '):
            if line.split()[-1] not in target_sods:
                continue
            site, point, soln, tech, start, end, axes, u, n, e, sod = line.split()
            assert (site, point, tech) == (sites[sod][0], sites[sod][1], sites[sod][3])
            assert axes == 'UNE'
            epoch(start)
            epoch(end)
            offsets.setdefault(sod, []).append((number, soln, start, end, u, n, e))
    reference = dict((line[:20].strip(), line[20:].strip()) for _, line in parsed['FILE/REFERENCE']
                     if line[:20].strip())
    points = read_csv('slr_point_level_admission_v88')
    frame = {r['station']: r for r in read_csv('station_frame_epoch_propagation')
             if r['frame'] == 'SLRF2020'}
    sessions = read_csv('swarm_lra_station_optical_correction_v88')
    clocks = {(r['date'], r['station'], r['session']): r
              for r in read_csv('crd_time_realization_audit')}
    ecc_rows, geometry, uncertainty = [], [], []
    for date in DATES:
        target = datetime.fromisoformat(date)
        end_day = target + timedelta(seconds=86399)
        for r in stations:
            site, sod, domes = r['station'], r['CRD_SOD'], r['DOMES']
            a, point, b, technique, site_line = sites[sod]
            assert (a, b, technique) == (site, domes, 'L')
            [(line, soln, start, end, u, n, e)] = [
                row for row in offsets[sod] if covers(row[2], row[3], target, end_day)
            ]
            une = tuple(map(float, (u, n, e)))
            marker = domes[5] == 'M'
            assert marker == any(une) and (marker or domes[5] == 'S')
            count = sum(p['date'] == date and p['system_ID'] == sod for p in points)
            common = dict(date=date, station=site, SOD=sod, DOMES=domes, point_code=point)
            ecc = dict(common, SINEX_solution=soln, valid_from=start, valid_to=end,
                       Up_m=u, North_m=n, East_m=e, SITE_ID_line=site_line,
                       SITE_ECCENTRICITY_line=line, source=SOURCE, observed_points=count,
                       reference='ground marker to optical axes' if marker else 'axes intersection by definition',
                       status='ECCENTRICITY_EVIDENCE_READY')
            ecc_rows.append(ecc)
            base = frame[site]
            assert (base['DOMES'], base['point']) == (domes, point)
            seg_start, seg_end = base['documented_segment'].split(' to ')
            assert covers(seg_start, seg_end, target, end_day), (site, date)
            dt = (target - epoch(base['ref_epoch'])).total_seconds() / (86400 * 365.25)
            origin = [float(base['STA' + a]) for a in 'XYZ']
            velocity = [float(base['VEL' + a]) for a in 'XYZ']
            xyz = [p + dt*v for p, v in zip(origin, velocity)]
            lat, lon, local = basis(*xyz)
            offset = [dot(column, une) for column in zip(*local)]
            srp = [p + shift for p, shift in zip(xyz, offset)]
            years = (target - datetime(2015, 1, 1)).total_seconds() / (86400 * 365.25)
            translate = [-0.0014, -0.0009 - 0.0001*years, 0.0014 + 0.0002*years]
            itr14 = [p*(1 - 0.42e-9) + tr for p, tr in zip(srp, translate)]
            row = dict(ecc, ref_epoch=base['ref_epoch'], source_frame='SLRF2020',
                       source_coordinate='SLRF2020_POS_VEL_20260205.snx via V88 station_frame_epoch_propagation.csv',
                       base_solution=base['solution'], base_segment=base['documented_segment'],
                       dt_Julian_year=dt, geodetic_lat_deg=math.degrees(lat), lon_deg=math.degrees(lon),
                       method='linear epoch propagation + UNE using WGS84 local normal; IGN 2020 to 2014 Helmert',
                       uncertainty='UNQUANTIFIED_TOTAL', geometry_scope='STATIC_SLRF2020_AXIS_INTERSECTION',
                       status='SRP_GEOMETRY_READY', instantaneous_IGb14='PARTIAL')
            for prefix, values in [('reference', origin), ('velocity', velocity), ('linear', xyz),
                                   ('offset', offset), ('SRP_SLRF2020', srp),
                                   ('SRP_ITRF2014_candidate', itr14)]:
                for axis, value in zip('XYZ', values):
                    row[f'{prefix}_{axis}_{"m_per_yr" if prefix == "velocity" else "m"}'] = value
            geometry.append(row)
            uncertainty.append(dict(common, source_epoch=base['ref_epoch'],
                position_formal_sigma_m=';'.join(base['STA'+a+'_formal_sigma'] for a in 'XYZ'),
                velocity_formal_sigma_m_per_yr=';'.join(base['VEL'+a+'_formal_sigma'] for a in 'XYZ'),
                PSD='NOT_EVALUATED; no ITRF2020 site PSD applied',
                displacement='NOT_EVALUATED; tides, atmosphere/ocean loading, pole tide',
                UNE_uncertainty='NOT_PROVIDED_IN_SINEX_RECORD',
                ITRF2014_to_IGb14='NO_VERIFIED_LOCAL_TIE_OR_CONVENTION_TRANSFORM',
                total_uncertainty='UNKNOWN', status='PARTIAL'))
    write_csv('station_eccentricity_epoch_match_v89', ecc_rows)
    write_csv('station_srp_coordinate_reconstruction_v89', geometry)
    write_csv('station_frame_uncertainty_v89', uncertainty)
    notes = {
        '7090': '2014 monument-to-axis survey occupation; log includes 2020 timing cable change',
        '7105': 'Use 2012:152 to 2024:089 UNE; subsequent Greenbelt UNE excluded',
        '7110': 'SLRF2020 solution 4 from 2019 discontinuity; no new UNE implied by solution break',
        '7824': 'Historic point B / S007; log transition 2022-08-30; point C / S008 SOD start 2025:074',
        '7841': '2022-10-04 equipment installations postdate target session',
    }
    session_results = []
    for session in sessions:
        site = session['station']
        clock = clocks[session['date'], site, session['session']]
        assert clock['system_ID'] == session['system_ID']
        logfile = ROOT / f'data/raw/swarm_a_slr_v87/{LOGS[site]}.log'
        assert logfile.exists()
        session_results.append(dict(session, site_log=logfile.name,
            site_log_sha256=sha256(logfile.read_bytes()).hexdigest(),
            historical_note=notes.get(site, 'No additional dated system-to-CRD calibration tie established'),
            CRD_UTC_realization=clock['realization'],
            H4_start=clock['UTC_H4_start'], H4_end=clock['UTC_H4_end'],
            historical_configuration='CRD_C0_C1_C2_C3_FROM_ACTUAL_SESSION',
            calibration='UNKNOWN_NO_DATED_END_TO_END_TRANSFER_OR_UNCERTAINTY'))
    write_csv('station_history_config_audit_v89', session_results)
    indexed = {(r['date'], r['SOD']): r for r in geometry}
    assert sum(int(r['matching_points']) for r in sessions) == len(points) == 272
    for r in points:
        g = indexed[r['date'], r['system_ID']]
        r.update(V88_eccentricity=r['eccentricity'], V88_station_SRP=r['station_SRP'],
                 eccentricity='ECCENTRICITY_EVIDENCE_READY', station_SRP='SRP_GEOMETRY_READY',
                 DOMES=g['DOMES'], geometry_scope=g['geometry_scope'],
                 station_optical_configuration='PARTIAL_CRD_HISTORICAL_COMPONENT_IDS',
                 station_time_calibration='UNKNOWN', station_range_reference='BLOCKED',
                 full_range_ready=False)
        assert r['formal_range_admission'] == 'BLOCKED'
    write_csv('slr_point_level_admission_v89', points)
    status = json.loads((V88 / 'formal_gate_snapshot.json').read_text())
    status.update(eccentricity_ready_stations=len(stations), epoch_eccentricity_matches=len(ecc_rows),
                  static_SRP_geometry_ready_stations=len(stations), final_IGb14_SRP_ready_stations=0,
                  station_range_reference_ready_stations=0, geometry_improved_points=len(points),
                  full_range_ready_points=0)
    write_json('formal_gate_snapshot', status)
    reference_history = parsed['INPUT/HISTORY'][0][1].strip()
    write_json('ilrs_une_download_receipt', dict(url=SOURCE, http_status=200, bytes=len(data),
        sha256=sha256(data).hexdigest(), downloaded_utc='2026-12-03T08:24:37Z',
        distribution_filename=RAW.name, sinex_header=lines[0],
        description=reference['DESCRIPTION'], input=reference['INPUT'],
        input_history_header=reference_history, previous_file='slrecc.250513.ILRS.une.snx',
        nominal_distribution_date='2026-05-27', internal_generation_epoch='26:036:12000',
        earliest_header_epoch='68:041:00000', end_epoch='00:000:00000 (open sentinel)',
        blocks=list(parsed), scope='ILRS station occupation eccentricities, not station clock or calibration',
        uncertainty='Per-record covariance not supplied', publisher_checksum='UNAVAILABLE'))


if __name__ == '__main__':
    main()
