"""Record raw March24 SC_ADYN/STRAATT evidence without changing any force setting."""
from collections import Counter
import json
from pathlib import Path
import urllib.parse
import zipfile

from astropy.time import Time
import cdflib
import numpy as np

from audit_swarm_orbit_forces_v104 import mass_and_thrust
from orbit.swarm_force_inputs import cdf_epoch_utc64
from prepare_fourcastden_swarm_observation_v1 import bounded_get
from run_swarm_high_degree_gravity_v105 import EX, RAW, ROOT, prior

BASE = 'https://swarm-diss.eo.esa.int/'
DAY = '20230324'
START, END = np.datetime64('2023-03-24T06:59:52'), np.datetime64('2023-03-24T12:59:52')


def official(product, family):
    filename = f'SW_OPER_{product}_1B_{DAY}T000000_{DAY}T235959_0601.CDF.ZIP'
    local = RAW/'esa_auxiliary'
    if local.resolve()!=local:
        raise ValueError('Invalid evidence output directory')
    local.mkdir(exist_ok=True)
    archive = local/filename
    remote = f'swarm/Level1b/Latest_baselines/{family}/Sat_A/{filename}'
    url = BASE+'?'+urllib.parse.urlencode(dict(do='download',file=remote))
    transfer = bounded_get(url, archive, 12*2**20)
    with zipfile.ZipFile(archive) as zip_data:
        members = zip_data.infolist()
        if sum(x.file_size for x in members)>24*2**20 or zip_data.testzip() is not None:
            raise ValueError('Unacceptable ESA archive')
        cdf_names = [x for x in members if x.filename.endswith('.cdf')]
        if len(cdf_names)!=1:
            raise ValueError('Expected exactly one product CDF')
        member = cdf_names[0]
        if Path(member.filename).name!=member.filename or not member.filename.startswith(filename.split('.CDF')[0]):
            raise ValueError('CDF archive identity mismatch')
        target=local/member.filename
        with target.open('xb') as output:
            output.write(zip_data.read(member))
    # Keep only public source identity, content hashes and sizes.
    return target, dict(url=url, zip_bytes=archive.stat().st_size, zip_sha256=prior.sha(archive),
                        CDF_bytes=target.stat().st_size,CDF_sha256=prior.sha(target),
                        CDF_member=member.filename, member_crc32=f'{member.CRC:08x}')


def raw_counts(data, field, interval):
    values = data.varget(field, **interval)
    return dict(Counter(str(int(value)) for value in values.ravel()))


def summarize(path, product, start, end):
    with cdflib.CDF(path) as data:
        attrs = data.globalattsget()
        if attrs['File_Version']!=['0601'] or data.varinq('Timestamp').Data_Type_Description!='CDF_EPOCH':
            raise ValueError('CDF product version or UTC time type mismatch')
        stamp=cdf_epoch_utc64(data.varget('Timestamp'))
        if len(stamp)!=86400 or np.any(np.diff(stamp)<=np.timedelta64(0,'ns')):
            raise ValueError('Unexpected product sampling')
        left,right=map(int,np.searchsorted(stamp,[start,end],side='left'))
        interval=dict(startrec=left,endrec=right-1)
        summary=dict(version='0601',raw_samples=right-left,first_UTC=str(stamp[left]),
                     last_UTC=str(stamp[right-1]),metadata_reference=attrs.get('Ref_Doc'),
                     admission='PARTIAL_RAW_RECORDS_ONLY')
        if product=='SC_ADYN':
            for field,unit in [('m_SC','kg'),('dt_thr','s'),('f_thr','mN')]:
                if data.varattsget(field)['UNITS']!=unit:
                    raise ValueError(f'Unexpected unit for {field}')
            mass=data.varget('m_SC',**interval)
            dt=data.varget('dt_thr',**interval)
            tf=data.varget('f_thr',**interval)
            if not np.isfinite(mass).all() or np.any(mass<=0):
                raise ValueError('Nonfinite mass')
            summary.update(mass_range_kg=[float(mass.min()),float(mass.max())],
                nonzero_on_time_rows=int(np.count_nonzero(np.any(dt>0,axis=1))),
                nonzero_nominal_force_rows=int(np.count_nonzero(np.any(tf!=0,axis=1))),
                flags_platform_raw=raw_counts(data,'Flags_Platform',interval),
                area_vector_units={key:data.varattsget(key).get('UNITS') for key in
                                   ('A_head','A_right','A_left','A_down')})
        else:
            q=data.varget('q',**interval)
            finite=np.isfinite(q).all(axis=1)
            summary.update(finite_quaternion_rows=int(finite.sum()),flags_q_raw=raw_counts(data,'Flags_q',interval),
                           maneuver_id_raw=raw_counts(data,'Maneuver_Id',interval),
                           quaternion_component_order_and_quality_dictionary='UNVERIFIED')
    return summary


def main():
    evidence = dict(march24={},limits=dict(
        actual_effective_area='UNKNOWN; published orbit-frame vectors need geometry, basis and visibility',
        physical_Cd_and_reference_area='UNKNOWN; no certified matched gas-surface and reference-area model',
        net_thrust='UNKNOWN; nonzero on-time is an event candidate, nominal zero cannot exclude impulse',
        quality_policy='Raw 0601 codes only. Issue 5.13 mapping does not establish version-specific quality.',
        integrated_into_force=False))
    for product, family in [('SC_ADYN','SC_xDYN'),('STRAATT','STRxATT')]:
        try:
            path, receipt = official(product, family)
            evidence['march24'][product]=dict(receipt,**summarize(path,product,START,END))
        except (OSError, ValueError, RuntimeError, KeyError, zipfile.BadZipFile) as error:
            evidence['march24'][product]=dict(status='NOT_AVAILABLE',reason=str(error))
    jan = Time('2023-01-04T06:59:52',scale='utc')
    from astropy.time import TimeDelta
    _, evidence['january4_SC_ADYN'] = mass_and_thrust('2023-01-04',jan + TimeDelta(np.arange(361)*60, format='sec'))
    jan_att=next((ROOT/'data/raw/swarm_physical_force_readiness_v1/extracted').glob('*STRAATT*20230104*0601_MDR_SAT_AT.cdf'))
    evidence['january4_STRAATT'] = dict(CDF_sha256=prior.sha(jan_att),
        **summarize(jan_att,'STRAATT',np.datetime64('2023-01-04T06:59:52'),np.datetime64('2023-01-04T12:59:52')))
    prior.dump(EX/'aerodynamic_evidence_status.json',evidence)
    print(json.dumps(evidence,indent=2))


if __name__=='__main__':
    main()
