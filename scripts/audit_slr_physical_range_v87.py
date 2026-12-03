"""Audit CRD v1 sessions and compare two COM interpolants at transmit epochs."""
import csv
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from evaluation.sp3_reader import read_sp3
from orbit.frames import configure_time_data, gps_calendar_to_time
from verify_sp3_interpolation_v86 import polynomial

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'experiments/thermosphere_slr_physical_range_v87'
RAW = ROOT/'data/raw/swarm_a_slr_v87'
V86 = ROOT/'experiments/thermosphere_slr_zg_reference_v86'
V85 = ROOT/'experiments/thermosphere_swarm_reference_quality_v85'
FLAG_NAMES = ('release', 'troposphere_applied', 'CoM_applied', 'receive_amplitude_applied',
              'station_system_delay_applied', 'spacecraft_delay_applied', 'range_type', 'quality_alert')
LIGHT_SPEED = 299792458


def table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def session_blocks(data):
    for block in re.split(rb'(?im)(?=^h1\s)', data):
        if block.strip():
            records = {}
            for line in block.decode('ascii').splitlines():
                if line.strip():
                    kind, *fields = line.split()
                    records.setdefault(kind.lower(), []).append(fields)
            yield records


def interpolate(times, orbit, transmit):
    right = np.searchsorted(times, transmit)
    assert 0 < right < len(times) and times[right]-times[right-1] == 10
    start = min(max(right-3, 0), len(times)-6)
    idx = slice(start,start+6)
    p5, v5 = polynomial(times[idx], orbit.positions_m[idx], transmit)
    pair = slice(right-1,right+1)
    hermite = CubicHermiteSpline(times[pair]-transmit, orbit.positions_m[pair], orbit.velocities_m_s[pair])
    return dict(fraction=(transmit-times[right-1])/10, polynomial_one_sided=right-3!=start,
                support_margin_s=min(transmit-times[0],times[-1]-transmit),
                position_delta_m=float(np.linalg.norm(hermite(0)-p5)),
                velocity_delta_m_s=float(np.linalg.norm(hermite(0, 1)-v5)))


def main():
    configure_time_data()
    inventory, meteorology, points, sensitivity = [], [], [], []
    pins = {r['day']:r for r in csv.DictReader((V85/'sp3com_0201_header_audit.csv').open())}
    for receipt in json.loads((V86/'slr_raw_data_receipts.json').read_text()):
        date = datetime.strptime(receipt['day'],'%Y%m%d')
        path, = (ROOT/'data/raw/swarm_a_reference_v85/extracted').glob(f"*SP3ACOM*{receipt['day']}T235942_0201/*.sp3")
        assert sha256(path.read_bytes()).hexdigest()==pins[receipt['day']]['SHA256']
        orbit = read_sp3(path)
        assert (orbit.frame,orbit.time_system,orbit.satellite_id,orbit.interval_s)==('IGb14','GPS','L47',10)
        assert all(not (f['maneuver'] or '').strip() and not (f['prediction'] or '').strip() for f in orbit.orbit_flags)
        utc = gps_calendar_to_time(orbit.epochs).utc.to_datetime()
        times = np.array([(t-date).total_seconds() for t in utc])
        path = ROOT/'data/raw/swarm_a_slr_v86'/receipt['local_selected_file']
        data = path.read_bytes()
        assert sha256(data).hexdigest()==receipt['selected_sha256']
        for number, s in enumerate(session_blocks(data),1):
            h4, = s['h4']
            h2, = s['h2']
            h3, = s['h3']
            assert s['h1'][0][0].upper()=='CRD' and int(s['h1'][0][1])==1 and int(h3[1])==1306702 and int(h3[2])==8007
            assert tuple(map(int,h4[1:4]))==(date.year,date.month,date.day)
            flags = dict(zip(FLAG_NAMES,map(int,h4[13:] ),strict=True))
            assert [flags[k] for k in FLAG_NAMES[1:]]==[0,0,0,1,0,2,0]
            base = dict(date=date.date().isoformat(),station=int(h2[1]),session=number)
            config = {x[2]:float(x[1]) for x in s['c0']}
            masks = dict(zip(('c0','c1','c2','c3','calibration_40','calibration_41'),
                             [len(s.get(k, [])) for k in ('c0','c1','c2','c3','40','41')]))
            mets = np.array([list(map(float,m[:4])) for m in s.get('20',[])])
            assert mets.ndim==2 and len(mets)>0 and np.isfinite(mets).all()
            assert np.all((mets[:,1]>0)&(mets[:,2]>0)&(mets[:,3]>=0)&(mets[:,3]<=100))
            np_records = s['11']
            offsets = []
            inside = 0
            for ordinal, record in enumerate(np_records,1):
                t, tof = map(float,record[:2])
                config_id, event = record[2:4]
                assert 0<=t<86400 and 0<tof<1 and event=='2' and config_id in config
                nearest = int(np.argmin(np.abs(mets[:,0]-t)))
                offsets.append(abs(mets[nearest,0]-t))
                # Accept a rounded millisecond epoch match before requiring a two-sided bracket.
                inside += offsets[-1]<=0.00051 or min(mets[:,0])<=t<=max(mets[:,0])
                points.append(dict(**base,point=ordinal,transmit_UTC_seconds_raw=record[0],
                    two_way_TOF_s_raw=record[1],observed_range_equivalent_m=repr(LIGHT_SPEED*tof/2),
                    system_config=config_id,wavelength_nm=config[config_id],
                    epoch_event=event, normal_point_window_s=record[4], raw_shots=record[5],
                    bin_rms_ps=record[6], remaining_CRD11_fields=' '.join(record[7:]),
                    met_seconds_of_day=mets[nearest,0], pressure_hPa=mets[nearest,1],
                    temp_K=mets[nearest,2], relative_humidity_pct=mets[nearest,3],**flags))
                sensitivity.append(dict(**base,point=ordinal,**interpolate(times,orbit,t)))
            inventory.append(dict(**base,station_time_scale=h2[-1],
                utc_h4_start=' '.join(h4[1:7]),utc_h4_end=' '.join(h4[7:13]),
                normal_points=len(np_records),wavelength_nm=';'.join(str(x) for x in sorted(set(config.values()))),
                **masks,**flags))
            meteorology.append(dict(**base,valid_record20=len(mets),normal_points=len(np_records),
                time_matched_or_bracketed=inside,max_nearest_met_gap_s=max(offsets),
                p_hPa_min=min(mets[:,1]),p_hPa_max=max(mets[:,1]),T_K_min=min(mets[:,2]),T_K_max=max(mets[:,2]),
                RH_pct_min=min(mets[:,3]),RH_pct_max=max(mets[:,3]),
                weather_status='BRACKET_OR_ROUNDED_MATCH' if inside==len(np_records) else 'EDGE_NO_BRACKET_PRESENT',
                formal_delay='NOT_COMPUTED_GEOMETRY_UNADMITTED'))
    assert len(points)==272 and len(inventory)==16
    table(OUT/'crd_v1_session_quality.csv',inventory)
    table(OUT/'station_meteorology_readiness.csv',meteorology)
    table(OUT/'slr_transmit_interpolation_sensitivity.csv',sensitivity)
    table(RAW/'normal_points_decoded_local.csv',points)


if __name__=='__main__':
    main()
