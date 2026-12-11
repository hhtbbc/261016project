"""Freeze initial-product admissibility before examining forecast residuals."""
from datetime import datetime, timezone
import json
import time
from xml.etree import ElementTree

from astropy.time import Time
import numpy as np

from evaluation.sp3_reader import read_sp3
from orbit.frames import gps_calendar_to_time
import run_swarm_initial_state_comparison_v106 as run

prior=run.prior
ESA='https://swarm-diss.eo.esa.int/'
FAST='https://lps25.esa.int/lps25-presentations/poster/Swarm%20as%20Space%20Weather%20mission%20L1%20and%20L2%20Fast%20data%20processing.pdf'
MOD='https://doi.org/10.57780/esa-5966e05'
COM='https://doi.org/10.57780/esa-8579355'


def mod_evidence(date, asset):
    started=time.perf_counter()
    sp3=asset['members']['.sp3']
    hdr=asset['members']['.hdr']
    run.history.v98.v96.verify(run.RAW/sp3['name'],sp3['sha256'])
    run.history.v98.v96.verify(run.RAW/hdr['name'],hdr['sha256'])
    header=ElementTree.parse(run.RAW/hdr['name']).getroot()
    if header.findtext('.//File_Version')!='0601' or header.findtext('.//File_Type')!='MODA_SC_1B':
        raise ValueError('Incorrect official MOD product')
    raw=read_sp3(run.RAW/sp3['name'])
    if (raw.satellite_id,raw.frame,raw.time_system,raw.interval_s,raw.declared_epochs)!=('L47','IGS08','GPS',1.,86400):
        raise ValueError('MOD orbit identity differs')
    epochs=gps_calendar_to_time(raw.epochs)
    start=Time(header.findtext('.//Validity_Start').removeprefix('UTC='),scale='utc')
    epoch=Time(date+'T06:59:52',scale='utc')
    if abs((epochs[0]-start).sec)>1e-6:
        raise ValueError('Native GPS epoch does not match official UTC product start')
    eligible=np.flatnonzero((epochs-epoch).sec<=1e-6)
    index=int(eligible[-1])
    if raw.orbit_flags[index]['prediction'] not in ('',' ',None):
        raise ValueError('MOD initial epoch has prediction flag')
    pv=np.r_[raw.positions_m[index],raw.velocities_m_s[index]]
    if not np.isfinite(pv).all() or np.linalg.norm(pv[3:])==0:
        raise ValueError('Missing native velocity')
    meta=prior.read_json(run.history.v98.v96.EX/f'{date}_inputs.json')
    l2=run.ROOT/meta['sp3']
    run.history.v98.v96.verify(l2.with_suffix('.HDR'),meta['hdr_sha256'])
    lineage=ElementTree.parse(l2.with_suffix('.HDR')).getroot()
    inputs=[x.text for x in lineage.findall('.//File_Name')]
    created=header.findtext('.//Creation_Date')
    if not Time(created.removeprefix('UTC='),scale='utc')>epoch:
        raise ValueError('Revisit preregistered retrospective status')
    return dict(product='MODA_SC_1B',version='0601',native_UTC=epochs[index].isot,age_s=float((epoch-epochs[index]).sec),
      coverage_UTC=[epochs[0].isot,epochs[-1].isot],position_velocity_SI=pv.tolist(),
      native_GPS=str(raw.epochs[index]),satellite='Swarm-A / L47 / 39452',frame='IGS08',
      source_engine='ESOC NAPEOS BAHN, SP3-c PV',units_raw=['km','dm/s'],
      HDR_creation_UTC=created,archive_mtime_UTC=datetime.fromtimestamp(asset['listing_mtime_unix'],timezone.utc).isoformat(),
      t0_availability='RETROSPECTIVE_INITIAL_STATE',published_at=None,
      craft_reference_point='UNRESOLVED for this product; ORB:CoN is a loading-frame convention label',
      exact_MOD_filename_in_evaluation_SP3_HDR=sp3['name'] in inputs,
      SP3_input_GNSS=[x for x in inputs if x and 'GPSA_RO' in x],
      covariance=None,quality_indicators='HDR 000 and SP3 header exponent 6; no epoch covariance',
      additional_reason='No validated IGS08 realization and spacecraft reference-point bridge to current IGS20 CoM protocol',
      reads_after_t0_used_for_state=False,admissible_I1=False,sp3_sha256=sp3['sha256'],
      HDR_sha256=hdr['sha256'],read_and_extract_s=time.perf_counter()-started)


def main():
    all_assets=prior.read_json(run.EX/'MOD_acquisition_receipt.json')['dates']
    fast=[json.loads(p.read_text()) for p in sorted(run.RAW.glob('fast_probe_*.json'))]
    rows,records=[],{}
    columns=('date','candidate','version','satellite','coverage','epoch','processing_time','availability',
             'time_system','frame','PV_units','reference_point','precision_evidence','shared_lineage','admission','source')
    def add(*values):
        rows.append(dict(zip(columns,values,strict=True)))
    nrt='No dated native P/V with an archived release receipt was located in the bounded inquiry'
    for date in run.DATES:
        day=date.replace('-','')
        asset=all_assets.get(day,{})
        mod=mod_evidence(date,asset) if 'members' in asset else asset
        records[date]=mod
        if 'frame' in mod:
            add(date,'ESA MODA_SC','0601','Swarm-A L47',' to '.join(mod['coverage_UTC']),mod['native_UTC'],
                mod['HDR_creation_UTC'],'RETROSPECTIVE_INITIAL_STATE','GPS','IGS08','km; dm/s',
                mod['craft_reference_point'],mod['quality_indicators'],
                'Exact MOD input named in evaluation SP3 HDR' if mod['exact_MOD_filename_in_evaluation_SP3_HDR'] else 'POD/GNSS family',
                'BLOCKED_I1',MOD)
        else:
            add(date,'ESA MODA_SC','0601','Swarm-A L47',None,None,None,'UNVERIFIED',None,None,None,None,
                None,None,'NOT_AVAILABLE',MOD)
        add(date,'ESA Fast MOD',None,'Swarm-A',None,None,None,'AVAILABILITY_UNVERIFIED',None,None,None,None,
            None,'Fast-chain metadata, date-specific lineage unverified',nrt,FAST)
        add(date,'Onboard GNSS NAV / external state vector',None,'Swarm-A',None,None,None,'AVAILABILITY_UNVERIFIED',
            None,None,None,None,None,'No admissible dated native navigation state; RINEX is observation data',
            'NOT_AVAILABLE',ESA)
        receipt=prior.read_json(run.EX/'initial_state_receipts.json')[date]
        add(date,'V98 TLE',None,'39452',receipt['I0']['tle_epoch'],receipt['t0'],None,'AVAILABILITY_UNVERIFIED',
            'UTC/TLE; GCRS state','TEME','m; m/s after SGP4','TLE spacecraft state convention',
            'No covariance', 'TLE lineage independent of V106 scoring setup','I0_ENGINEERING_BASELINE','V98 frozen receipt')
        l2,_=run.reference(date)
        l2meta=l2.metadata['sources'][0]
        add(date,'ESA SP3ACOM','0203','Swarm-A L47',f'{l2.times[0].isot} to {l2.times[-1].isot}',
            receipt['t0'],l2meta['hdr_creation_date'],'RETROSPECTIVE_INITIAL_STATE','GPS','IGS20',
            'km; dm/s','CoM product contract','No calibrated epoch covariance','Same product used for future scoring',
            'I2_ORACLE_DIAGNOSTIC',COM)
    prior.table(run.EX/'initial_state_source_matrix.csv',rows)
    prior.dump(run.EX/'initial_state_availability.json',dict(
        strict_I1_available=False,MOD=records,fast_queries=fast,fast_limit='three bounded directory probes plus one failed path',
        independent_real_time_PV='NOT_AVAILABLE in this bounded inquiry',
        source_refs=[MOD,COM,ESA,FAST,'https://www.ngs.noaa.gov/igsacc/procedures/'],
        SP3='Oracle only; no independent future scoring and no origin availability claim'))
    prior.dump(run.EX/'independent_candidate_states.json',{})
    print('I1 not admitted; I2 diagnostic retained',flush=True)


if __name__=='__main__':
    prior.configure_time_data()
    main()
