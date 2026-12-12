"""Compare official COM/KIN positions on exact epochs and record product lineage."""
from datetime import datetime, timedelta
from collections import Counter
import csv
import json
from xml.etree import ElementTree

import astropy.units as u
from astropy.utils import iers
import erfa
import fitz
import numpy as np

from acquire_swarm_aux_orbman_v118 import EX,RAW,RES,ROOT,dump,sha
from analyze_swarm_orbman_v118 import table
from evaluation.sp3_reader import read_sp3
from evaluation.orbit_metrics import rac_errors
from orbit.frames import configure_time_data, gps_calendar_to_time, transform_state

COM_EX=ROOT/'experiments/swarm_nonadjacent_validation_v116/20260721'
DAY='2026-07-21'
ORIGIN=np.datetime64(DAY+'T06:00:02','ns')
START=np.datetime64(DAY+'T00:00:00','ns')


def parse_kin(path):
    """Read this single-satellite position-only SP3-d without imputing missing epochs."""
    epochs,xyz=[],[]
    with path.open(encoding='ascii') as stream:
        head=stream.readline()
        cadence=float(stream.readline().split()[3])
        if not head.startswith('#dP') or head[46:51].strip()!='IGc20':
            raise ValueError('Unexpected native KIN mode/datum')
        epoch=None
        system=None
        for line in stream:
            if line.startswith('%c') and system is None:
                system=line.split()[3]
            elif line.startswith('*'):
                if epoch is not None:
                    raise ValueError('Missing P record')
                row=line.split()
                epoch=datetime(*map(int,row[1:6]))+timedelta(seconds=float(row[6]))
            elif line.startswith('P'):
                if epoch is None or line[1:4]!='L47':
                    raise ValueError('Unexpected KIN satellite or duplicated P')
                values=np.array([float(line[i:i+14]) for i in (4,18,32)])
                if not np.isfinite(values).all() or np.any(abs(values)>=999999) or not np.any(values):
                    raise ValueError('Invalid KIN position')
                epochs.append(epoch)
                xyz.append(values*1000.)
                epoch=None
            elif line.startswith('V'):
                raise ValueError('Unexpected V record in position-only KIN')
        if (epoch is not None or system!='GPS' or len(epochs)!=int(head[32:39])
                or any(b<=a for a,b in zip(epochs,epochs[1:]))):
            raise ValueError('KIN epoch/time validation failed')
    return epochs,np.array(xyz),cadence


def header(path, family):
    root=ElementTree.parse(path)
    name=root.findtext('.//File_Name')
    if (name!=path.stem or root.findtext('.//File_Type')!=family+'_2_'
            or root.findtext('.//File_Version')!='0203' or root.findtext('.//Mission')!='Swarm'):
        raise ValueError('Swarm HDR version/identity mismatch')
    return dict(name=name, description=root.findtext('.//File_Description'),
                raw_inputs=sorted(x.text for x in root.findall('.//List_of_Input_File_Names/File_Name')),
                quality_indicator=root.findtext('.//Quality_Indicator'), product_err=root.findtext('.//Product_Err'),
                time_coverage=[root.findtext('.//Validity_Start'),root.findtext('.//Validity_Stop')], SHA256=sha(path))


def exact_match(com,kin):
    return np.intersect1d(com,kin,assume_unique=True,return_indices=True)


def utc_grid(native_gps, time):
    """Use integer seconds when the frozen GPS date has a verified 18 s offset."""
    native = np.array(native_gps,dtype='datetime64[ns]')
    utc = native-np.timedelta64(18,'s')
    numerical = time.utc.to_value('datetime64').astype('datetime64[ns]')
    if np.any(abs(numerical-utc)>np.timedelta64(1,'us')):
        raise ValueError('Independent GPS calendar UTC grid does not agree')
    return utc


def orbit_pair(com_path,kin_path):
    co=read_sp3(com_path)
    if (co.time_system,co.satellite_id,co.frame)!=('GPS','L47','IGc20'):
        raise ValueError('Unexpected COM UTC/frame mapping')
    epochs,raw,cadence=parse_kin(kin_path)
    native_gaps=np.diff(np.array(epochs,dtype='datetime64[s]'))/np.timedelta64(1,'s')
    kin_utc=gps_calendar_to_time(epochs)
    com_utc=gps_calendar_to_time(co.epochs)
    # Product labels are exact GPS calendar seconds. Join first in the native
    # epoch representation, then independently cross-check the UTC epochs.
    com_grid=utc_grid(co.epochs,com_utc)
    kin_grid=utc_grid(epochs,kin_utc)
    stamp,i,j=exact_match(com_grid,kin_grid)
    np.testing.assert_allclose((com_utc[i]-kin_utc[j]).sec,0,rtol=0,atol=1e-8)
    t=com_utc[i]
    window=(stamp>=START)&(stamp<=ORIGIN)
    i,j,t,stamp=i[window],j[window],t[window],stamp[window]
    if len(i)==0:
        raise ValueError('No exact epochs in analysis interval')
    p,v=transform_state(co.positions_m[i],co.velocities_m_s[i],t,'ITRS','GCRS')
    xp,yp=iers.earth_orientation_table.get().pm_xy(t)
    q=erfa.c2t06a(t.tt.jd1,t.tt.jd2,t.ut1.jd1,t.ut1.jd2,xp.to_value(u.rad),yp.to_value(u.rad))
    np.testing.assert_allclose(np.einsum('nji,nj->ni',q,co.positions_m[i]),p,rtol=0,atol=1e-6)
    delta=np.einsum('nji,nj->ni',q,raw[j]-co.positions_m[i])
    rac=rac_errors(delta,p,v)
    norm=np.linalg.norm(delta,axis=1)
    table(RES/'com_kin_exact_epochs.csv',[dict(UTC=str(stamp[n]),gps=co.epochs[i[n]].isoformat(),
          KIN_minus_COM_3D_m=float(norm[n]),R_m=float(rac[n,0]),A_m=float(rac[n,1]),C_m=float(rac[n,2]))
          for n in range(len(stamp))])
    limits=(np.datetime64(DAY+'T04:20:02.756'), np.datetime64(DAY+'T05:52:54.757'))
    windows={}
    for name,m in [('before_main_nominal_force',stamp<limits[0]),
                   ('during_main_nominal_force',(stamp>=limits[0])&(stamp<=limits[1])),
                   ('after_main_nominal_force_to_t0',stamp>limits[1])]:
        windows[name]=dict(n=int(m.sum()),position_RMS_m=float(np.sqrt(np.mean(norm[m]**2))) if m.any() else None,
            RAC_RMS_m=np.sqrt(np.mean(rac[m]**2,axis=0)).tolist() if m.any() else None)
    anchors=[]
    previous=ROOT/'results/swarm_initial_state_diagnosis_v117/pre_origin_residual_samples.csv'
    with previous.open() as inp:
        base = {np.datetime64(r['utc'],'ns'):float(r['A_m']) for r in csv.DictReader(inp) if r['date']=='20260721'}
    for hh in ('04:20:02','05:00:02','05:30:02','06:00:02'):
        epoch=np.datetime64(DAY+'T'+hh,'ns')
        match=np.flatnonzero(stamp==epoch)
        if not len(match):
            anchors.append(dict(UTC=str(epoch), status='MISSING_EXACT_KIN', position_m=None,
                                KIN_minus_COM_A_m=None,TLE_minus_COM_A_m=base[epoch],TLE_minus_KIN_A_COM_basis_m=None))
            continue
        k=match[0]
        anchors.append(dict(UTC=str(epoch),status='EXACT',position_m=float(norm[k]),
                            KIN_minus_COM_A_m=float(rac[k,1]),TLE_minus_COM_A_m=base[epoch],
                            TLE_minus_KIN_A_COM_basis_m=float(base[epoch]-rac[k,1])))
    table(RES/'orbit_anchor_comparison.csv', anchors)
    return dict(KIN=dict(mode='P only', velocity_records=0, frame='IGc20', satellite='L47', time_system='GPS',
                         stated_cadence_s=cadence, observed_native_gap_s_histogram=dict(Counter(map(str,native_gaps))),
                         epochs=len(epochs), first_UTC=kin_utc[0].isot, last_UTC=kin_utc[-1].isot,
                         one_second_slots_missing=86400-len(epochs)),
                COM=dict(mode='P/V',frame=co.frame,satellite=co.satellite_id,
                         time_system=co.time_system,epochs=len(co.epochs),cadence_s=co.interval_s),
                matched_before_including_t0=len(i), possible_COM_anchors=int(np.count_nonzero(
                    (com_grid>=START)&(com_grid<=ORIGIN))),
                native_exact_only=True, windows=windows,
                position_RMS_m=float(np.sqrt(np.mean(norm**2))), max_position_m=float(norm.max()),
                TLE_along_source_SHA256=sha(previous))


def main():
    acquisition=json.loads((EX/'acquisition.json').read_text())
    baseline=json.loads((COM_EX/'config.json').read_text())
    com=ROOT/baseline['reference']
    for path in (com,com.with_suffix('.HDR')):
        if sha(path)!=baseline['assets'][str(path.relative_to(ROOT))]:
            raise ValueError('Original COM source changed')
    items={}
    for family in ('SP3AKIN','SP3AVAL'):
        entry=acquisition[family]
        if entry['status']!='DOWNLOADED_CRC_CHECKED':
            raise ValueError('Reference acquisition incomplete')
        for rec in entry['members']:
            path=RAW/rec['name']
            if sha(path)!=rec['SHA256']:
                raise ValueError('New reference SHA integrity check failed')
            items[family,path.suffix]=path
    kin,pdf=items['SP3AKIN','.sp3'],items['SP3AVAL','.pdf']
    headers={f:header(p,f) for f,p in [
        ('SP3ACOM',com.with_suffix('.HDR')),('SP3AKIN',items['SP3AKIN','.HDR']),('SP3AVAL',items['SP3AVAL','.HDR'])]}
    common=sorted(set.intersection(*(set(x['raw_inputs']) for x in headers.values())))
    dump(EX/'reference_headers.json',dict(products=headers, identical_input_names=common))
    configure_time_data()
    analysis=orbit_pair(com,kin)
    dump(EX/'com_kin_comparison.json',analysis)
    with fitz.open(pdf) as report:
        if len(report)!=9:
            raise ValueError('Unexpected VAL report structure')
    # Manual transcription of figure annotations, not statistics inferred from pixels.
    dump(EX/'sp3val_review.json',dict(PDF_SHA256=sha(pdf),pages=9,
        review='Manual reading of rendered official pages; individual residuals/normal-point records unavailable',
        page_1='GNSS visibility, 86400 epochs shown',
        page_2='Post-fit GNSS and empirical acceleration panels; shaded segment near thrust interval, no event class or exact endpoints labelled',
        page_6=dict(plot='24h SP3K versus RDOD',reported_center_and_spread_m={'R':[.001,.013],'A':[.000,.007],'C':[.000,.006]}),
        page_7='Overlap with 2026/201 previous-day RDOD',
        page_8=dict(SLR_day_label_mm=[-14.6,11.9], coverage='Two visible groups near ~01 and ~15 GPS hours; none shown 04:20–06:00 UTC'),
        page_9=dict(Irkutsk_IRKL_mm=[-21.1,7.5],Monument_P_MOBLAS_4_mm=[.7,3.0]),
        reported_plus_minus_not_relabelled_as_RMS=True,
        independent_SLR_observation_inside_primary_activity_window='NOT_SHOWN',
        official_event_classification='NOT_PROVIDED'))
    rows = [
      ('TLE','Space-Track via SatChecker','Tracking composition unknown','unknown','UNKNOWN','TEME SGP4','UTC','UNKNOWN','Frozen prediction prior'),
      ('SP3COM','ESA/DUT','GPSA_RO','MOD, STRAATT, SC_ADYN; dynamic model','CoM','IGc20','GPS','COMMON_PROCESSING_LINEAGE','Reduced-dynamic position and velocity; historical score'),
      ('SP3KIN','ESA/DUT','Same GPSA_RO','Same MOD, STRAATT and SC_ADYN; kinematic fixed ambiguities','Precise orbit product centre-of-mass convention','IGc20','GPS','PARTIALLY_INDEPENDENT','Different estimator, common raw inputs; position-only cross-check'),
      ('SP3VAL','ESA/DUT','Same GPS; report also includes SLR residuals','Same four HDR input files; SLR ranging observations in report','SLR target model not fully declared in PDF','Report','GPS plot labels','COMMON_PROCESSING_LINEAGE','Quality report; independent SLR observable only at displayed epochs'),
      ('SC_ADYN','ESA Swarm L1B','Platform telemetry','Named by all three POD headers','Platform axes/point unresolved for thrust','Thrust frame UNKNOWN','UTC','COMMON_PROCESSING_LINEAGE','Nominal thrust and timing evidence'),
      ('STRAATT','ESA Swarm L1B','Star trackers','Named by all three POD headers; references AUXAORBMAN 0732','Spacecraft attitude record','ITRF and spacecraft per product definition; force transform unresolved','UTC','COMMON_PROCESSING_LINEAGE','Raw attitude identification codes'),
      ('AUXAORBMAN','Swarm product reference','unknown','Explicitly referenced by STRAATT','unknown','UNKNOWN','UNKNOWN','UNKNOWN','Exact referenced version not obtained'),
      ('GPSxNAV','ESA Swarm FAST','Onboard GNSS','Common FAST input families, different date in V108 receipt','unknown','ITRF implementation unknown','GPS','COMMON_PROCESSING_LINEAGE','Initial state blocked'),
      ('FAST MOD','ESA Swarm FAST','GNSS','Common FAST input families; July OPER MOD differs from FAST','unknown','IGS08 implementation unknown','GPS','COMMON_PROCESSING_LINEAGE','Initial state blocked'),
    ]
    keys='product generator primary_inputs auxiliary_inputs physical_point frame time_system independence role'.split()
    detail={
      'TLE':('UNKNOWN','UNKNOWN','SGP4 distinct'),
      'SP3COM':('YES','YES','Reduced dynamic'),
      'SP3KIN':('YES','YES','Different estimator; shared MOD prior input'),
      'SP3VAL':('YES for GNSS panels; separate SLR observable','YES','Evaluates COM and KIN'),
      'SC_ADYN':('UNKNOWN','Pod shares this product','Platform input to POD'),
      'STRAATT':('Not applicable to raw star tracker measurement','Pod shares this product','Attitude input to POD'),
      'AUXAORBMAN':('UNKNOWN','STRAATT cites exact ID','UNKNOWN'),
      'GPSxNAV':('Shared FAST GNSS family','Shared FAST input names; target date not asserted','Onboard navigation'),
      'FAST MOD':('Shared FAST GNSS family','Shared FAST input names; target date not asserted','MED/POD model; exact model sharing UNKNOWN')}
    table(EX/'orbit_reference_lineage.csv',[dict(zip(keys,row), shares_GNSS=detail[row[0]][0],
          shares_attitude=detail[row[0]][1], shares_dynamics=detail[row[0]][2]) for row in rows])


if __name__=='__main__':
    main()
