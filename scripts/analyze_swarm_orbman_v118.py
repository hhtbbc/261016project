"""Read verified platform CDFs and align their distinct native UTC grids."""
from collections import Counter
import csv
import gzip
import json
from zipfile import ZipFile

import cdflib
import numpy as np

from acquire_swarm_aux_orbman_v118 import AUX, EX, RAW, RES, ROOT, dump, sha

V117 = ROOT/'experiments/swarm_initial_state_diagnosis_v117'
BEGIN = np.datetime64('2026-07-21T00:00:00', 'ns')
ORIGIN = np.datetime64('2026-07-21T06:00:02', 'ns')
UNKNOWN = 'UNKNOWN'


def table(path, rows):
    if path.resolve() != path or not path.is_relative_to(ROOT):
        raise ValueError('Expected project-local output')
    with path.open('x', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def check_product(receipt, version='0602'):
    archive, cdf = (ROOT/receipt[k] for k in ('path','cdf_path'))
    if (receipt['file_version'] != version or sha(archive) != receipt['zip_SHA256']
            or sha(cdf) != receipt['cdf_SHA256']):
        raise ValueError('Platform product version or SHA mismatch')
    with ZipFile(archive) as z:
        member = z.getinfo(cdf.name)
        if z.testzip() is not None or f'{member.CRC:08x}' != receipt['crc32']:
            raise ValueError('Platform product CRC mismatch')
    return cdf


def native_time(cdf):
    if cdf.varinq('Timestamp').Data_Type_Description != 'CDF_EPOCH':
        raise ValueError('Need CDF_EPOCH UTC')
    times = cdflib.cdfepoch.to_datetime(cdf.varget('Timestamp')).astype('datetime64[ns]')
    if (len(times)!=86400 or np.any(np.isnat(times)) or str(times[0])[:10]!='2026-07-21'
            or np.max(np.abs(np.diff(times)-np.timedelta64(1,'s'))) > np.timedelta64(5,'ms')):
        raise ValueError('Unexpected native cadence/coverage')
    return times


def align_seconds(dyn, att):
    """Match nearest known UTC second within 0.5 s, without modifying timestamps."""
    if not len(att) or np.any(np.diff(att) <= np.timedelta64(0,'ns')):
        raise ValueError('Attitude grid must increase')
    right = np.searchsorted(att, dyn).clip(0,len(att)-1)
    left = (right-1).clip(0)
    idx = np.where(abs(dyn-att[left]) <= abs(dyn-att[right]), left,right)
    distance = (att[idx]-dyn)/np.timedelta64(1,'s')
    keep = (abs(distance) <= .5) & (att[idx] < ORIGIN) & (dyn < ORIGIN)
    if len(set(idx[keep])) != int(keep.sum()):
        raise ValueError('Ambiguous alignment')
    return idx, distance, keep


def event_span(clock, mask, product, field, value):
    i = np.flatnonzero(mask)
    blocks = np.split(i, np.flatnonzero(np.diff(clock[i])>np.timedelta64(120,'s'))+1)
    return [dict(product=product, field=field, raw_value=value, first_UTC=str(clock[b[0]]),
                 last_UTC=str(clock[b[-1]]), records=len(b), event_id=UNKNOWN, interpretation='OBSERVATION_CLUSTER')
            for b in blocks if len(b)]


def main():
    receipt = json.loads((V117/'platform_download.json').read_text())
    with cdflib.CDF(check_product(receipt['SC_ADYN'])) as sc, cdflib.CDF(check_product(receipt['STRAATT'])) as st:
        for c in (sc,st):
            attrs=c.globalattsget()
            if attrs['Mission']!=['Swarm'] or attrs['File_Version']!=['0602']:
                raise ValueError('CDF product identity mismatch')
        attrs = st.globalattsget()
        aux = [v[0] for k,v in attrs.items() if k.startswith('File_Name_') and AUX in v[0]]
        if aux != [AUX]:
            raise ValueError('STRAATT exact auxiliary reference differs')
        dyn, att = native_time(sc), native_time(st)
        for k, unit in [('dt_thr','s'),('f_thr','mN'),('m_SC','kg')]:
            if sc.varattsget(k)['UNITS'] != unit:
                raise ValueError('Unexpected platform unit')
        dr, ar = (np.flatnonzero((p>=BEGIN)&(p<ORIGIN)) for p in (dyn,att))
        dt, force, mass, branch, ds = (sc.varget(k,startrec=int(dr[0]),endrec=int(dr[-1])) for k in
                                     ('dt_thr','f_thr','m_SC','thr_set','SyncStatus'))
        code, q, flag, ats = (st.varget(k,startrec=int(ar[0]),endrec=int(ar[-1])) for k in
                              ('Maneuver_Id','q','Flags_q','SyncStatus'))
        # Find continuous raw-code runs on the full day, including whether a
        # run seen at t0 continues beyond it.
        codes = st.varget('Maneuver_Id')
    if (dt.shape!=(len(dr),12) or force.shape!=(len(dr),3) or q.shape!=(len(ar),4)
            or not np.isfinite(dt).all() or not np.isfinite(force).all() or
            not np.isfinite(mass).all() or np.any(mass<=0)):
        raise ValueError('Unexpected platform field shape or value')
    dyn = dyn[dr]
    all_att = att
    att = att[ar]
    idx, offset, good = align_seconds(dyn, att)
    idx_good = idx[good]
    active_dt, active_f = np.any(dt!=0,axis=1), np.any(force!=0,axis=1)
    code2 = code==2
    runs = [r for r in np.split(np.arange(len(codes)),np.flatnonzero(np.diff(codes)!=0)+1) if codes[r[0]]==2]
    annotation = [dict(first_UTC=str(all_att[r[0]]),last_UTC=str(all_att[r[-1]]),rows=len(r)) for r in runs]
    clusters = (event_span(dyn,active_dt,'SC_ADYN','dt_thr','nonzero seconds')+
                event_span(dyn,active_f,'SC_ADYN','f_thr','nonzero nominal mN')+
                event_span(att,code2,'STRAATT','Maneuver_Id','2'))
    table(RES/'telemetry_segments.csv', clusters)
    ids = np.flatnonzero(good)
    aligned = RAW/'aligned_native_telemetry.csv.gz'
    if aligned.resolve()!=aligned:
        raise ValueError('Unexpected local output path')
    with gzip.open(aligned,'xt',newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['SC_ADYN_UTC','STRAATT_UTC','offset_s','raw_Maneuver_Id',
                         *[f'dt_thr_{i}_s' for i in range(12)],*[f'f_thr_{i}_mN' for i in range(3)],
                         'reported_mass_kg','raw_thr_set','SC_ADYN_SyncStatus',
                         *[f'raw_q_{i}' for i in range(4)],'Flags_q','STRAATT_SyncStatus'])
        for i,j in zip(ids,idx_good):
            writer.writerow([dyn[i],att[j],offset[i],code[j],*dt[i],*force[i],mass[i],branch[i],ds[i],
                             *q[j],flag[j],ats[j]])
    observed = dict(
        window_UTC=[str(BEGIN),str(ORIGIN)], strictly_before_origin=True, time_system='UTC CDF_EPOCH',
        SC_ADYN_rows=len(dyn), STRAATT_rows=len(att), SC_ADYN_dt_thr_nonzero_rows=int(active_dt.sum()),
        SC_ADYN_f_thr_nonzero_rows=int(active_f.sum()), STRAATT_raw_code_counts=dict(Counter(map(str,code))),
        paired_rows=int(good.sum()), nominal_force_nonzero_paired_code_2=int(np.count_nonzero(active_f[good]&(code[idx_good]==2))),
        dt_thr_nonzero_paired_code_2=int(np.count_nonzero(active_dt[good]&(code[idx_good]==2))),
        nominal_force_nonzero_all_paired=int(np.count_nonzero(active_f[good])),
        offset_s_range=[float(offset[good].min()),float(offset[good].max())],
        raw_code_2_daily_runs=annotation, finite_quaternion_rows=int(np.isfinite(q).all(axis=1).sum()),
        spacecraft_mass_field_kg_range=[float(mass.min()),float(mass.max())],
        SC_ADYN_thr_set_raw_counts=dict(Counter(map(str,branch))), STRAATT_Flags_q_counts=dict(Counter(map(str,flag))),
        code_2_mapping=UNKNOWN, attitude_to_force_transform=UNKNOWN, actual_impulse=UNKNOWN, actual_delta_v=UNKNOWN,
        auxiliary_reference=AUX, aligned_local_SHA256=sha(aligned))
    dump(EX/'telemetry_alignment.json', observed)
    fieldnames='event_id maneuver_type start_time end_time command_time execution_status thruster_id attitude_status dt_thr f_thr reference_frame actual_impulse evidence_source confidence'.split()
    row=dict.fromkeys(fieldnames, UNKNOWN)
    row.update(attitude_status='Raw code 2 observed; meaning unverified',
               dt_thr=f'{active_dt.sum()} nonzero rows; seconds', f_thr=f'{active_f.sum()} nominal nonzero rows; mN',
               evidence_source='Verified SC_ADYN 0602 and STRAATT 0602 UTC records; no AUX event joined',
               confidence='TELEMETRY_OBSERVATIONS_ONLY')
    table(EX/'event_correspondence.csv',[row])


if __name__ == '__main__':
    main()
