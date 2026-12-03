"""Catalog historical geodetic candidates and spacecraft records without admitting a range model."""
import csv
from datetime import datetime, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
from cdflib import CDF, cdfepoch

from audit_slr_physical_range_v87 import ROOT, OUT, RAW, table

STATIONS = {'1873':'SIML','1893':'KTZL','7090':'YARL','7105':'GODL','7110':'MONL',
            '7824':'SFEL','7840':'HERL','7841':'POT3'}


def snx_epoch(token, fallback):
    if token=='00:000:00000':
        return fallback
    yy, day, sec = map(int,token.split(':'))
    return datetime(1900+yy if yy>50 else 2000+yy,1,1)+timedelta(days=day-1,seconds=sec)


def snx_sections(lines, stations):
    grouped = defaultdict(dict)
    interval = {}
    site = {}
    section = ''
    for line in lines:
        if line.startswith('+'):
            section = line[1:].strip()
        if not line.startswith(' '):
            continue
        fields = line.split()
        if section=='SITE/ID' and fields[0] in stations:
            site[tuple(fields[:2])] = fields[2]
        if section in ('SOLUTION/EPOCHS','SOLUTION/DISCONTINUITY') and fields[0] in stations and fields[3] in ('C','L'):
            if section=='SOLUTION/EPOCHS' or fields[6]=='P':
                interval[tuple(fields[:3])] = fields[4:6]
        if section=='SOLUTION/ESTIMATE' and fields[2] in stations and fields[1] in ('STAX','STAY','STAZ','VELX','VELY','VELZ'):
            grouped[tuple(fields[2:5])][fields[1]] = (fields[5],fields[-2],fields[-1])
    return grouped,interval,site


def station_rows():
    p14 = RAW/'ITRF2014-ILRS-TRF.SNX.gz'
    p20 = RAW/'SLRF2020_POS_VEL_20260205.snx'
    with gzip.open(p14,'rt',encoding='ascii') as f:
        a, data_interval, ids14 = snx_sections(f,STATIONS)
    _, breaks, _ = snx_sections((RAW/'ITRF2014-soln-slr.snx').read_text().splitlines(),STATIONS)
    with p20.open() as f:
        b, bounds20, ids20 = snx_sections(f,STATIONS)
    target = {'7090':('2021-06-21','2022-06-21'),**{s:('2022-06-21',) for s in STATIONS if s!='7090'}}
    rows=[]
    for frame, vals, intervals, ids in [('ITRF2014_ILRS',a,breaks,ids14),('SLRF2020',b,bounds20,ids20)]:
        for (st,pt,sol), estimates in sorted(vals.items()):
            if st=='7824' and pt!='B':
                continue
            span=intervals.get((st,pt,sol))
            if frame=='ITRF2014_ILRS' and not span and any(k[:2]==(st,pt) for k in intervals):
                continue
            for day in target[st]:
                date=datetime.fromisoformat(day)
                if span and not snx_epoch(span[0],datetime.min)<=date<snx_epoch(span[1],datetime.max):
                    continue
                if not all(k in estimates for k in ('STAX','STAY','STAZ','VELX','VELY','VELZ')):
                    continue
                values = {k:v[1] for k,v in estimates.items()}
                sigmas = {k+'_formal_sigma':v[2] for k,v in estimates.items()}
                ref = snx_epoch(estimates['STAX'][0], None)
                years = (date-ref).total_seconds()/(365.25*86400)
                linear = {f'linear_{axis}_m_at_UTC00': float(values['STA'+axis]) +
                          years*float(values['VEL'+axis]) for axis in 'XYZ'}
                rows.append(dict(date=day,station=st,point=pt,DOMES=ids.get((st,pt),''),
                    solution=sol,frame=frame,ref_epoch=estimates['STAX'][0],position_units='m',velocity_units='m/yr',
                    **values,**sigmas,**linear,documented_segment=' to '.join(span) if span else 'no separate discontinuity record',
                    ITRF2014_observation_span=' to '.join(data_interval.get((st,pt,sol),[])) if frame=='ITRF2014_ILRS' else '',
                    status='REFERENCE_EPOCH_CANDIDATE_NO_FINAL_SRP'))
    return rows


def distribution(values):
    u,n=np.unique(values,return_counts=True)
    return ';'.join(f'{int(x)}:{int(y)}' for x,y in zip(u,n))


def spacecraft_rows():
    raw_points=list(csv.DictReader((RAW/'normal_points_decoded_local.csv').open()))
    rows=[]
    for path in sorted(RAW.glob('*/*.cdf')):
        name=path.name
        attitude='STRAATT' in name
        if not (attitude or 'SC_ADYN' in name):
            continue
        day=datetime.strptime(name.split('_')[5][:8],'%Y%m%d').date().isoformat()
        target=np.array([float(r['transmit_UTC_seconds_raw']) for r in raw_points if r['date']==day])
        d=CDF(path)
        t=cdfepoch.to_datetime(d.varget('Timestamp'))
        sec=(t-np.datetime64(day))/np.timedelta64(1,'s')
        assert np.all(np.diff(sec)>0)
        right=np.searchsorted(sec,target)
        assert np.all((right>0)&(right<len(sec)))
        allowed_support=np.stack((right-1,right),axis=1)
        use=np.unique(allowed_support)
        q=d.varget('q' if attitude else 'r_CoG')
        flags = d.varget('Flags_q' if attitude else 'Flags_Platform')
        sync=d.varget('SyncStatus')
        opt=d.varget('Maneuver_Id' if attitude else 'm_SC')
        rows.append(dict(date=day,file=name,CDF_time=d.varinq('Timestamp').Data_Type_Description,
            first=str(t[0]),last=str(t[-1]),records=len(t),target_transmit_points=len(target),
            points_with_two_finite_support=int(np.isfinite(q[allowed_support]).all(axis=(1,2)).sum()),
            largest_support_interval_s=max(sec[right]-sec[right-1]),flag_support_distribution=distribution(flags[use]),
            points_with_nonzero_flag=int((flags[allowed_support]!=0).any(axis=1).sum()),
            sync_support_distribution=distribution(sync[use]),
            maneuver_support_distribution=distribution(opt[use]) if attitude else '',
            q_norm_max_delta=float(np.abs(np.linalg.norm(q[use],axis=1)-1).max()) if attitude else '',
            mass_kg_min='' if attitude else min(opt[use]),mass_kg_max='' if attitude else max(opt[use]),
            vector_component_min=';'.join(map(str,np.min(q[use],axis=0))) if not attitude else '',
            vector_component_max=';'.join(map(str,np.max(q[use],axis=0))) if not attitude else '',
            status='0601_CANDIDATE_NOT_0402_INPUT_OR_CM_RANGE_ADMISSION',
            sha256=sha256(path.read_bytes()).hexdigest()))
    return rows


if __name__=='__main__':
    table(OUT/'station_historical_coordinate_inventory.csv',station_rows())
    rows=spacecraft_rows()
    table(OUT/'swarm_attitude_product_readiness.csv',[r for r in rows if 'STRAATT' in r['file']])
    table(OUT/'swarm_com_lra_offset_audit.csv',[r for r in rows if 'SC_ADYN' in r['file']])
