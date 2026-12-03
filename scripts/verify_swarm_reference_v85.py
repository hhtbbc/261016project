"""Verify downloaded ESA archive bytes and read only allowed metadata and orbital states."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
from netCDF4 import Dataset

from audit_swarm_reference_v85 import DATA, OUT, ROOT
from evaluation.sp3_reader import read_sp3
from orbit.frames import configure_time_data, gps_calendar_to_time


def identity(directory, stem, day):
    header = ElementTree.parse(directory / (stem + '.HDR'))
    assert header.findtext('.//Fixed_Header/File_Name') == stem
    assert header.findtext('.//Fixed_Header/Mission') == 'Swarm'
    assert header.findtext('.//Fixed_Header/File_Version') == stem[-4:]
    assert day in header.findtext('.//Validity_Stop').replace('-', '')
    return header


def orbit_row(path, day, header):
    orbit = read_sp3(path)
    lines = path.read_text(encoding='ascii').splitlines()
    assert lines[-1].strip() == 'EOF' and lines[0].startswith('#dV')
    assert orbit.satellite_id == 'L47' and orbit.declared_epochs == 8640
    assert orbit.time_system == 'GPS' and orbit.frame == 'IGb14' and orbit.interval_s == 10
    assert 'center of mass' in header.findtext('.//File_Description')
    assert not np.any(np.all(orbit.velocities_m_s == 0, axis=1))
    assert np.max(np.abs(orbit.velocities_m_s)) < 10000
    assert all(lines[i][0]=='*' and lines[i+1].startswith('PL47') and lines[i+2].startswith('VL47')
               for i in range(22, len(lines)-1, 3))
    utc = gps_calendar_to_time(orbit.epochs).utc
    start = np.datetime64(f'{day[:4]}-{day[4:6]}-{day[6:]}', 's')
    dns_epochs = start + np.arange(2880) * np.timedelta64(30, 's')
    ticks = utc.to_datetime().astype('datetime64[s]')
    assert np.all(np.diff(ticks) == np.timedelta64(10, 's'))
    step = np.linalg.norm(np.diff(orbit.positions_m, axis=0), axis=1)
    velocity_check = np.linalg.norm(
        np.diff(orbit.positions_m, axis=0) / 10 -
        (orbit.velocities_m_s[1:] + orbit.velocities_m_s[:-1]) / 2, axis=1)
    return dict(day=day, status='INTEGRITY_PASS', SP3='d/V', satellite='L47', frame=orbit.frame,
                time_system='GPS', reference='CoM per paired HDR', source_MOD='0402',
                GPS_first=orbit.epochs[0].isoformat(), GPS_last=orbit.epochs[-1].isoformat(),
                UTC_first=utc[0].isot, UTC_last=utc[-1].isot, interval_s=10,
                P_records=len(orbit.positions_m), V_records=len(orbit.velocities_m_s),
                missing_or_duplicate_PV=0, series_gaps=0, P_maneuver_flags=sum(x['maneuver']=='M' for x in orbit.orbit_flags),
                P_prediction_flags=sum(x['prediction']=='P' for x in orbit.orbit_flags),
                max_chord_m=round(float(max(step)),3),
                max_secant_minus_mean_velocity_m_s=round(float(max(velocity_check)),6),
                DNSAPOD_30s_exact_UTC_matches=len(np.intersect1d(ticks,dns_epochs)),
                P_unit='km', V_unit='dm/s', SHA256=sha256(path.read_bytes()).hexdigest())


def main():
    _, time_meta = configure_time_data()
    rows = json.loads((OUT / 'archive_receipts.json').read_text())
    orbit_rows = []
    for row in rows:
        assert row['status'] == 'ARCHIVE_PASS'
        file = DATA / 'original' / row['name']
        payload = file.read_bytes()
        assert len(payload) == row['bytes'] and sha256(payload).hexdigest() == row['sha256']
        stem = file.stem
        directory = DATA / 'extracted' / stem
        expected_suffix = '.sp3' if row['family'] == 'SP3ACOM' else '.pdf'
        with ZipFile(file) as archive:
            assert set(archive.namelist()) == {stem+'.HDR', stem+expected_suffix}
            assert archive.testzip() is None
            for member in row['members']:
                assert sha256(archive.read(member['name'])).hexdigest() == member['sha256']
                assert sha256((directory/member['name']).read_bytes()).hexdigest() == member['sha256']
        header = identity(directory, stem, row['day'])
        inputs = [node.text for node in header.findall('.//List_of_Input_File_Names/File_Name')]
        if row['family'] == 'SP3ACOM':
            assert any('MODA_SC_1B' in x and x.endswith('_0402.sp3') for x in inputs)
            orbit_rows.append(orbit_row(directory/(stem+'.sp3'), row['day'], header))
        if row['family'] == 'DNSAVAL':
            assert stem.replace('DNSAVAL','DNSAPOD')+'.cdf' in inputs
    with (OUT/'sp3com_0201_header_audit.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream, orbit_rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(orbit_rows)
    sample = ROOT/'experiments/thermosphere_summer_2021_research_fill_v67/data_local/a2/secondary_010.nc'
    with Dataset(sample) as nc:
        grid = {key: dict(dimensions=nc[key].dimensions, shape=nc[key].shape, units=getattr(nc[key],'units',''))
                if key in nc.variables else None for key in ('Z','ZG','ZGMID','DEN')}
    sources = [ROOT/'third_party/TIEGCM2.0/src'/f for f in ('addiag.F','lbc.F','cons.F','diags.F','getapex.F')]
    result = dict(archive_CRC_SHA_and_HDR_checks=len(rows), bytes=sum(r['bytes'] for r in rows),
                  SP3_geometry_checks=len(orbit_rows), NetCDF_header_only=grid,
                  local_source_SHA256={p.name:sha256(p.read_bytes()).hexdigest() for p in sources},
                  density_arrays_opened=0, prediction_or_propagation_runs=0)
    (OUT/'independent_verification.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
