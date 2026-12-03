"""Reconcile version, clock and station evidence without calculating SLR range."""
from collections import Counter
import csv
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import numpy as np
from astropy.time import Time
from cdflib import CDF, cdfepoch

from audit_slr_ancillary_v87 import snx_epoch
from audit_slr_physical_range_v87 import session_blocks, table
from orbit.frames import check_eop, configure_time_data

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'experiments/thermosphere_slr_reference_chain_v88'
RAW = ROOT/'data/raw/swarm_a_slr_v88'
OLD = ROOT/'experiments/thermosphere_slr_physical_range_v87'
OLD_RAW = ROOT/'data/raw/swarm_a_slr_v87'
V86 = ROOT/'experiments/thermosphere_slr_zg_reference_v86'
V85 = ROOT/'experiments/thermosphere_swarm_reference_quality_v85'
COM_RAW = ROOT/'data/raw/swarm_a_reference_v85/extracted'
CLOCKS = {3:'UTC(USNO)',4:'UTC(GPS)',7:'UTC(BIPM)'}


def csv_rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def input_trace():
    catalog = json.loads((OUT/'bounded_historical_catalogue_receipts.json').read_text())
    archive = ROOT/'data/raw/esa_0504_official_delivery_v83'
    rows = []
    for day in ('20210621','20220621'):
        iso = datetime.strptime(day,'%Y%m%d').date().isoformat()
        header, = COM_RAW.glob(f'*SP3ACOM*{day}T235942_0201/*.HDR')
        h = ET.parse(header)
        orbit = header.with_suffix('.sp3')
        pin, = (row for row in csv_rows(V85/'sp3com_0201_header_audit.csv') if row['day']==day)
        assert digest(orbit)==pin['SHA256']
        with orbit.open() as f:
            comments = [ln.strip() for _,ln in zip(range(22), f) if ln.startswith('/*')]
        creation = h.findtext('.//Creation_Date')
        rows.append(dict(date=iso,role='DELIVERED_COM',name=orbit.name,release='0201',creation_date=creation,
                         sha256=pin['SHA256'],authority=header.name,notes='; '.join(comments[0:2])))
        for value in h.findall('.//List_of_Input_File_Names/File_Name'):
            name = value.text
            assert '_0402' in name
            family = {'GPSA_RO':'GPSx_RO','STRAATT':'STRxATT','SC_ADYN':'SC_xDYN','MODA_SC':'MODx_SC'}
            folder, = [label for key,label in family.items() if key in name]
            relevant = [p for p in catalog if f'/{folder}/' in p['folder'] and day in p['target_days']]
            status = 'HDR_INPUT_NAME_ONLY'
            if relevant and all(p['status']=='WINDOW_COVERED' and p['matches'][day] and
                    all('_0402' not in x['name'] for x in p['matches'][day]) for p in relevant):
                status += '_0402_NOT_IN_QUERIED_WINDOWS'
            rows.append(dict(date=iso,role=status,name=name,release='0402',creation_date='UNKNOWN',
                             sha256='UNKNOWN',authority=header.name,notes='Source artifact and exact input processing metadata unavailable'))
        for p in sorted(OLD_RAW.glob(f'*{day}*0601.CDF/*.cdf')):
            hdr, = p.parent.glob('*.HDR')
            parsed = ET.parse(hdr)
            rows.append(dict(date=iso,role='AUXILIARY_REPROCESSED',name=p.name,release='0601',
                             creation_date=parsed.findtext('.//Creation_Date'),sha256=digest(p),
                             authority=hdr.name,notes='Later than delivered 0201 creation; equivalence with 0402 unproven'))
        for p in archive.glob(f'*{day}*0504/*.sp3'):
            rows.append(dict(date=iso,role='DNSAPOD_LINEAGE_ONLY',name=p.name,release='0504',
                             creation_date=ET.parse(p.with_suffix('.HDR')).findtext('.//Creation_Date'),
                             sha256=digest(p),authority=p.with_suffix('.HDR').name,
                             notes='External output point unverified; different product release from COM input'))
    return rows


def time_references(number, day_mjd, next_five):
    path = RAW/f'Circular-T-{number}.txt'
    text = path.read_text(encoding='ascii',errors='replace')
    lines = text.splitlines()
    mjdrow, = [line for line in lines if re.match(r'^\s*MJD\s+\d{5}',line)]
    mjds = [int(x) for x in re.findall(r'\b\d{5}\b',mjdrow)]
    s1, = [line for line in lines if line.startswith('USNO (Washington DC)')]
    values = [float(x) for x in s1.split(')')[1].split()]
    assert len(values)==len(mjds)+3 and next_five in mjds and next_five-5 in mjds
    ii = mjds.index(next_five)
    s4, = [line for line in lines if re.match(rf'^\s*JUN\s+21\s+{day_mjd}\s',line)]
    return dict(left=values[ii-1],right=values[ii],left_mjd=next_five-5,right_mjd=next_five,
                lab_u=values[-1],broadcast=float(s4.split()[3]),file=path.name,sha256=digest(path))


def metadata_by_day(day):
    candidate = {}
    for key, kind in [('att','STRAATT'),('dyn','SC_ADYN')]:
        path, = OLD_RAW.glob(f'*{kind}*{day.replace("-","")}*0601.CDF/*.cdf')
        d = CDF(path)
        time = cdfepoch.to_datetime(d.varget('Timestamp'))
        sec = (time-np.datetime64(day))/np.timedelta64(1,'s')
        assert np.all(np.diff(sec)>0)
        candidate[key] = [sec, d.varget('Flags_q' if key=='att' else 'Flags_Platform'), d.varget('SyncStatus'),
                          d.varget('Maneuver_Id') if key=='att' else None]
    return candidate


def support(meta, times):
    sec, flags, sync, maneuver = meta
    r = np.searchsorted(sec, times)
    assert np.all((r>0)&(r<len(sec)))
    return np.stack((flags[r-1],flags[r]),axis=1), np.stack((sync[r-1],sync[r]),axis=1), (
        np.stack((maneuver[r-1],maneuver[r]),axis=1) if maneuver is not None else None)


def fmt_pair(values):
    return ';'.join(str(int(x)) for x in values)


def session_audits():
    base = {(r['date'],int(r['session'])):r for r in csv_rows(OLD/'crd_v1_session_quality.csv')}
    stations = {r['station']:r for r in csv_rows(OLD/'station_eccentricity_and_site_log_inventory.csv')}
    refs = {
        '2021-06-21':time_references(402,59386,59389),
        '2022-06-21':time_references(414,59751,59754),
    }
    eop, _ = configure_time_data()
    clocks, optics, weather, points, eop_rows = [], [], [], [], {}
    for receipt in json.loads((V86/'slr_raw_data_receipts.json').read_text()):
        path = ROOT/'data/raw/swarm_a_slr_v86'/receipt['local_selected_file']
        assert digest(path)==receipt['selected_sha256']
        date = datetime.strptime(receipt['day'],'%Y%m%d').date().isoformat()
        cdf = metadata_by_day(date)
        ref = refs[date]
        mjd = Time(date,scale='utc').mjd
        midnight = Time(date,scale='utc').to_value('mjd')
        assert mjd==midnight and ref['left_mjd']<mjd<ref['right_mjd']
        eop_rows[date] = check_eop(Time([date+'T00:00:00',date+'T23:59:59'],scale='utc'),eop)
        for i, block in enumerate(session_blocks(path.read_bytes()),1):
            h2, = block['h2']
            h4, = block['h4']
            station, code = h2[1],int(h2[-1])
            exact_id=f'{int(h2[1]):04}{int(h2[2]):02}{int(h2[3]):02}'
            assert exact_id==stations[station]['system_ID']
            source=base[(date,i)]
            assert int(source['station_time_scale'])==code
            head=dict(date=date,station=station,session=i,system_ID=exact_id)
            obs=block['11']
            assert len(obs)==int(source['normal_points'])
            times=np.array([float(r[0]) for r in obs])
            assert len(times)==1 or np.all(np.diff(times)>0)
            nominal=''; lab_u=''; gps=''
            if code==3:
                nominal=round(float(np.interp(mjd+float(np.median(times))/86400,
                    [ref['left_mjd'],ref['right_mjd']],[ref['left'],ref['right']])),4)
                lab_u=ref['lab_u']
            if code==4:
                gps=ref['broadcast']
            log=OLD_RAW/stations[station]['site_log']
            clock_models=';'.join(re.findall(r'Frequency Standard Type\s*:\s*([^\r\n]+)',log.read_text(errors='replace')))
            clocks.append(dict(**head,H2_raw=h2[-1],realization=CLOCKS[code],points=len(obs),
                UTC_H4_start=' '.join(h4[1:7]),UTC_H4_end=' '.join(h4[7:13]),
                reference=ref['file'],reference_sha256=ref['sha256'],USNO_lab_UTC_minus_local_midpoint_ns=nominal,
                USNO_monthly_lab_u_ns=lab_u,BIPM_daily_UTC_minus_GPS_broadcast_ns=gps,
                applied_station_correction_ns='',station_clock_uncertainty_ns='UNKNOWN',
                station_log_clock_equipment=clock_models,
                status='PARTIAL_LAB_OR_BROADCAST_ONLY' if code in (3,4) else 'UNKNOWN_LOCAL_UTC_BIPM_LINK'))
            # C0 contains component IDs after the system configuration ID.
            equipment = {k:{r[1]:r for r in block.get(k,[])} for k in ('c1','c2','c3')}
            for cfg in block['c0']:
                components=cfg[3:]
                laser,detector,timer=[next((equipment[k][v] for v in components if v in equipment[k]),[])
                                     for k in ('c1','c2','c3')]
                optics.append(dict(**head,config=cfg[2],wavelength_nm=cfg[1],
                    laser=laser[2] if laser else '',laser_pulse_energy_mJ=laser[5] if laser else '',
                    laser_pulse_width_ps=laser[6] if laser else '',detector=detector[2] if detector else '',
                    detector_dark_count_kHz=detector[6] if detector else '',
                    detector_output_pulse=detector[7] if detector else '',
                    detector_external_processing=detector[12] if len(detector)>12 else '',
                    time_discriminator='UNVERIFIED_FROM_C2',timer=timer[4] if timer else '',
                    C3_time_source=timer[2] if timer else '',
                    C3_frequency_source=timer[3] if timer else '',
                    C3_recorded_epoch_delay_us=timer[6] if len(timer)>6 else '',
                    matching_points=sum(r[2]==cfg[2] for r in obs),
                    optical_target_response='UNKNOWN_NO_DATED_SWARM_SYSTEM_CALIBRATION'))
            m=np.array([[float(v) for v in r[:4]] for r in block['20']])
            assert np.all(np.diff(m[:,0])>=0)
            support_states=[]
            att_q, att_sync, att_maneuver=support(cdf['att'],times)
            dyn_f, dyn_sync,_=support(cdf['dyn'],times)
            for n,t in enumerate(times):
                distance=abs(m[:,0]-t)
                near=int(np.argmin(distance))
                r=int(np.searchsorted(m[:,0],t))
                bracket=0<r<len(m)
                status=('ROUNDED_TIME_MATCH' if distance[near]<=0.00051 else
                        'BRACKET_ONLY_REPRESENTATIVENESS_UNPROVEN' if bracket else 'NO_TEMPORAL_BRACKET')
                support_states.append((status,float(distance[near]),float(m[r,0]-m[r-1,0]) if bracket else None))
                points.append(dict(**head,point=n+1,CRD_integrity='PASS',clock='PARTIAL' if code in (3,4) else 'UNKNOWN',
                    station_XYZ='PARTIAL',station_SRP='BLOCKED',
                    eccentricity='PARTIAL' if stations[station]['N_m'] else 'UNKNOWN',
                    weather='BLOCKED' if status=='NO_TEMPORAL_BRACKET' else 'PARTIAL',weather_detail=status,
                    attitude='PARTIAL',q_flags_0601=fmt_pair(att_q[n]),q_sync_0601=fmt_pair(att_sync[n]),
                    maneuver_0601=fmt_pair(att_maneuver[n]),CoM='PARTIAL',dynamics_flags_0601=fmt_pair(dyn_f[n]),
                    dynamics_sync_0601=fmt_pair(dyn_sync[n]),LRA_geometry='PARTIAL',optical_response='UNKNOWN',
                    COM_delivered_identity='PASS',COM_fit_input_reproducibility='PARTIAL',
                    SLR_independence='UNKNOWN',formal_range_admission='BLOCKED'))
            counts=Counter(s[0] for s in support_states)
            spans=[s[2] for s in support_states if s[0].startswith('BRACKET')]
            pressure_blocks=re.findall(r'^12\.01\.\d+[^\n]*(?:\n[^\n]*)*?(?=^12\.|^\s*13\.|\Z)',
                                       log.read_text(errors='replace'),re.M)
            entries=[]
            for b in pressure_blocks:
                relevant = []
                for line in b.splitlines():
                    if any(k in line for k in ('Pressure Sensor Model','Recording Interval',
                                                'Height Diff to SRP','Calibration Interval')):
                        relevant.append(line.split(':',1)[-1].strip() or 'UNKNOWN')
                entries.append('|'.join(relevant))
            weather.append(dict(**head,N=len(obs),record20=len(m),record20_span_s=m[-1,0]-m[0,0],
                p_change_hPa=np.ptp(m[:,1]),temperature_change_K=np.ptp(m[:,2]),RH_change_percent=np.ptp(m[:,3]),
                match=counts['ROUNDED_TIME_MATCH'],bracket=counts['BRACKET_ONLY_REPRESENTATIVENESS_UNPROVEN'],
                unbracketed=counts['NO_TEMPORAL_BRACKET'],max_nearest_gap_s=max(x[1] for x in support_states),
                min_bracket_span_s=min(spans,default=''),max_bracket_span_s=max(spans,default=''),
                log_pressure_entries_model_interval_delta_height_calibration=';'.join(entries),
                operational_calibration_and_height='NOT_MATCHED_TO_SESSION',
                admissibility='PARTIAL_WITH_UNBRACKETED_POINTS' if counts['NO_TEMPORAL_BRACKET'] else 'PARTIAL_PHYSICAL_VALIDATION_PENDING'))
    return clocks,optics,weather,points,eop_rows


def frame_rows():
    rows=[]
    scale=1-0.42e-9
    for row in csv_rows(OLD/'station_historical_coordinate_inventory.csv'):
        epoch=datetime.fromisoformat(row['date'])
        ref=snx_epoch(row['ref_epoch'],None)
        years=(epoch-ref).total_seconds()/(365.25*86400)
        r=np.array([float(row['STA'+a]) for a in 'XYZ'])
        v=np.array([float(row['VEL'+a]) for a in 'XYZ'])
        p=r+years*v
        previous=np.array([float(row['linear_'+a+'_m_at_UTC00']) for a in 'XYZ'])
        assert np.max(np.abs(p-previous))<1e-7
        meta=dict(row)
        if row['frame']=='SLRF2020':
            # Global base-frame alignment only (Altamimi et al. Table 6).
            years2015=(epoch-datetime(2015,1,1)).total_seconds()/(365.25*86400)
            rate=np.array([0,-0.0001,0.0002])
            translation=np.array([-0.0014,-0.0009,0.0014])+years2015*rate
            tp=translation+scale*p
            tv=rate+scale*v
            assert np.max(np.abs((tp-translation)/scale-p))<1e-8
            assert np.max(np.abs((tv-rate)/scale-v))<1e-12
            meta.update(frame_mapping='ITRF2020_TO_ITRF2014_GLOBAL_CANDIDATE_ONLY',position_delta_mm=1000*np.linalg.norm(tp-p))
        else:
            tp=p
            tv=v
            meta.update(frame_mapping='ITRF2014_ILRS_CANDIDATE_NO_EXACT_IGb14_TIE',position_delta_mm='')
        for a,x,y in zip('XYZ',tp,tv):
            meta['ITRF2014_family_candidate_'+a+'_m']=x
            meta['ITRF2014_family_candidate_V'+a+'_m_per_yr']=y
        meta.update(added_SRP_or_displacements=False,final_IGb14_SRP_status='BLOCKED')
        rows.append(meta)
    return rows


def main():
    table(OUT/'slr_input_product_version_traceability.csv',input_trace())
    table(OUT/'station_frame_epoch_propagation.csv',frame_rows())
    clocks,optics,weather,points,eop=session_audits()
    assert len(clocks)==16 and len(points)==272
    for name,rows in [('crd_time_realization_audit.csv',clocks),('swarm_lra_station_optical_correction_v88.csv',optics),
                      ('weather_temporal_admissibility_v88.csv',weather),('slr_point_level_admission_v88.csv',points)]:
        table(OUT/name,rows)
    (OUT/'frozen_eop_coverage.json').write_text(json.dumps(eop,indent=2)+'\n')


if __name__=='__main__':
    main()
