"""Independent fixed-column, raw CRD and ERFA checks for the V89 audit."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import json
import math
import subprocess

from astropy.coordinates import EarthLocation
from astropy import units as u

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'experiments/thermosphere_slr_ilrs_eccentricity_v89'


def read_csv(name):
    with (OUT / (name + '.csv')).open() as stream:
        return list(csv.DictReader(stream))


def main():
    receipt = json.loads((OUT / 'ilrs_une_download_receipt.json').read_text())
    raw = (ROOT / 'data/raw/slr_ilrs_eccentricity_v89' / receipt['distribution_filename']).read_bytes()
    assert len(raw) == receipt['bytes'] == 113246
    assert sha256(raw).hexdigest() == receipt['sha256']
    lines = raw.decode().splitlines()
    sessions, points = Counter(), Counter()
    for crd in sorted((ROOT / 'data/raw/swarm_a_slr_v86').glob('*selected_station_sessions.crd')):
        date = next(day for day in ('20210621', '20220621') if day in crd.name)
        for line in crd.read_text().splitlines():
            fields = line.lower().split()
            if not fields:
                continue
            if fields[0] == 'h2':
                sod = f'{int(fields[2]):04d}{int(fields[3]):02d}{int(fields[4]):02d}'
            if fields[0] == 'h4':
                sessions[date, sod] += 1
            if fields[0] == '11':
                points[date, sod] += 1
    assert sum(sessions.values()) == 16 and sum(points.values()) == 272
    max_delta = 0
    geometry = read_csv('station_srp_coordinate_reconstruction_v89')
    assert len(geometry) == 16
    for r in geometry:
        date = r['date'].replace('-', '')
        sod = r['SOD']
        site = lines[int(r['SITE_ID_line']) - 1]
        ecc = lines[int(r['SITE_ECCENTRICITY_line']) - 1]
        assert site[9:18] == r['DOMES'] and site[-8:] == ecc[-8:] == sod
        assert site[6:8].strip() == ecc[6:8].strip() == r['point_code']
        expected = [float(ecc[a:b]) for a, b in [(45, 54), (54, 63), (63, 72)]]
        assert expected == [float(r[name+'_m']) for name in ('Up', 'North', 'East')]
        assert r['valid_from'] == ecc[16:28] and r['valid_to'] == ecc[29:41]
        key = date[:4] + ":172:"
        start, end = r["valid_from"], r["valid_to"]
        assert ("19" if start[:2] >= "50" else "20") + start <= key + "00000"
        assert end == "00:000:00000" or ("19" if end[:2] >= "50" else "20") + end >= key + "86399"
        assert points[date, sod] == int(r['observed_points'])
        base = [float(r['linear_'+a+'_m']) for a in 'XYZ']
        loc = EarthLocation.from_geocentric(*base, unit=u.m)
        phi, lam = loc.lat.rad, loc.lon.rad
        dx, dy, dz = (float(r['SRP_SLRF2020_'+a+'_m']) - b for a, b in zip('XYZ', base))
        radial = dx*math.cos(lam) + dy*math.sin(lam)
        recovered = [radial*math.cos(phi) + dz*math.sin(phi),
                     -radial*math.sin(phi) + dz*math.cos(phi),
                     dy*math.cos(lam) - dx*math.sin(lam)]
        max_delta = max(max_delta, *(abs(a-b) for a, b in zip(recovered, expected)))
    assert max_delta < 2e-9
    admission = read_csv('slr_point_level_admission_v89')
    assert Counter((r['date'].replace('-', ''), r['system_ID']) for r in admission) == points
    assert all(r['formal_range_admission'] == 'BLOCKED' and r['SLR_independence'] == 'UNKNOWN'
               for r in admission)
    history = ROOT / 'experiments/thermosphere_slr_reference_chain_v88'
    subprocess.run(['sha256sum', '-c', '--quiet', 'artifact_sha256.txt'], cwd=history, check=True)
    result = dict(status='PASS_STATIC_AUDIT_ONLY', fixed_column_SINEX_checks=16,
                  raw_CRD_H2_H4_sessions=16, raw_CRD_11_points=272,
                  raw_CRD_11_by_date={d: sum(n for (day, _), n in points.items() if day == d)
                                      for d in ('20210621','20220621')},
                  independent_geodesy='Astropy EarthLocation/ERFA WGS84 inverse projection',
                  max_absolute_UNE_round_trip_m=max_delta, final_IGb14_validated=False,
                  historical_V88_artifact_manifest='PASS', formal_OC_executed=False)
    (OUT / 'independent_verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(max_delta)


if __name__ == '__main__':
    main()
