"""Version-aware, read-only evidence checks for the frozen Swarm-A event window."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import csv
import json

import cdflib
import numpy as np

from analyze_swarm_orbman_v118 import check_product
from audit_swarm_maneuver_catalogue_v119 import EX, RAW, ROOT, TARGET, V118, R107, dump, sha, target_match

UTC = timezone.utc
ORIGIN = datetime(2026,7,21,6,0,2,tzinfo=UTC)
ORIGIN64 = np.datetime64('2026-07-21T06:00:02','ns')
DOC = ROOT/'data/raw/swarm_a_slr_v87/esa_level1b_product_definition.pdf'
V117 = ROOT/'experiments/swarm_initial_state_diagnosis_v117'
REQUIREMENTS = ('official_event', 'calibrated_force', 'force_frame', 'attitude_transform',
                'maneuver_mass_uncertainty', 'qualified_pre_state', 'uncertainty')


def gate(status):
    return all(status.get(key) == 'VERIFIED' for key in REQUIREMENTS)


def utc_utc(text):
    value=datetime.fromisoformat(text.replace('Z','+00:00'))
    if value.utcoffset()!=timedelta(0):
        raise ValueError('Explicit UTC offset required')
    return value


def validate_span(begin, stop, cutoff):
    return utc_utc(begin) < utc_utc(stop) < utc_utc(cutoff)


def verify_sha(path, expected):
    actual = sha(path)
    if actual != expected:
        raise ValueError(f'SHA mismatch: {path.name}')
    return actual


def aux_status(catalogue, acquisition=None):
    found = [x for r in catalogue['queried'] for x in r.get('exact_matches',[]) if target_match(x['name'])]
    if not found:
        return 'NOT_LISTED_IN_CHECKED_BRANCHES'
    if acquisition is None or acquisition.get('identity_status') != 'VERIFIED_EXACT_0732':
        return 'LISTED_NOT_ADMITTED'
    # A download alone cannot be accepted as a decoded event taxonomy.
    downloaded = acquisition['acquisition']
    path = ROOT/downloaded['raw_path']
    verify_sha(path, downloaded['SHA256'])
    if not target_match(path.name):
        raise ValueError('Wrong AUX identity')
    return 'VERIFIED_EXACT_FILE_ONLY'


def csv_out(name, rows):
    path = EX/name
    if path.resolve()!=path:
        raise ValueError('Expected physical project-local output')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def platform_metadata():
    reference=json.loads((V118/'definition_scope.json').read_text())
    actual=verify_sha(DOC, reference['SHA256'])
    receipts=json.loads((V117/'platform_download.json').read_text())
    observations={}
    for product, members in {
        'SC_ADYN':{'f_thr':'mN','dt_thr':'s','m_SC':'kg','thr_set':'-','Flags_Platform':'-'},
        'STRAATT':{'q':'-','Flags_q':'-','SyncStatus':'-','Maneuver_Id':'-'},
    }.items():
        receipt=receipts[product]
        path=check_product(receipt,'0602')
        with cdflib.CDF(path) as stream:
            root=stream.globalattsget()
            if root['File_Version']!=['0602'] or root['Mission']!=['Swarm'] or (
                    stream.varinq('Timestamp').Data_Type_Description!='CDF_EPOCH'):
                raise ValueError('Unknown platform source identity or epoch type')
            attrs={key:stream.varattsget(key) for key in members}
            for key, unit in members.items():
                if attrs[key]['UNITS']!=unit:
                    raise ValueError('Unexpected unit: '+key)
            observations[product]=dict(version='0602', source_SHA256=sha(path),
                                        timestamp='UTC CDF_EPOCH', CDF_attributes=attrs)
            if product=='SC_ADYN':
                # Additional field excluded from V118 output. Do not recreate
                # its UTC join or integrate the nominal forces.
                t=cdflib.cdfepoch.to_datetime(stream.varget('Timestamp',startrec=0,endrec=21602))
                n=int(np.searchsorted(t,ORIGIN64,side='left'))
                flag=stream.varget('Flags_Platform',startrec=0,endrec=n-1)
                active=np.flatnonzero(flag==16)
                observations[product].update(raw_flags_counts=dict(Counter(map(str,flag))),
                    raw_16_adjoining_runs=[
                        dict(first_utc=str(t[x[0]]),last_utc=str(t[x[-1]]),rows=len(x))
                        for x in np.split(active,np.flatnonzero(np.diff(active)>1)+1) if len(x)],
                    prefix_last_utc=str(t[n-1]), first_not_in_prefix_utc=str(t[n]))
    dump(EX/'field_definition_review.json',dict(
        source_document=dict(document='SW-RS-DSC-SY-0007', issue='5.27', date='2025-12-17', SHA256=actual,
                             access='Inherited original retained locally'),
        fields=[
          dict(field='dt_thr', status='DOCUMENTED_PRODUCT_FIELD', pages=[29,60],
               meaning='12 on-time channels in seconds, with on-time anchored by Timestamp in specification',
               remaining='Per-channel geometry, realized on-time verification and calibration'),
          dict(field='f_thr', status='NOMINAL_ONLY', pages=[29,60],
               meaning='Three nominal combined force components in mN',
               remaining='Frame/axes, calibration and achieved force'),
          dict(field='m_SC',status='DOCUMENTED_PRODUCT_FIELD',pages=[60],meaning='Spacecraft mass field in kg',
               remaining='Calibration/uncertainty for executed maneuver'),
          dict(field='Flags_Platform',status='PARTIAL',pages=[60],
               meaning='Table 6-7 describes value 16 as thruster firing; target CDF contains 320 raw 16 rows',
               remaining='Explicit 0602 compatibility/crosswalk and relation to a verified event ID'),
          dict(field='q',status='CONFLICTING_DIRECTIONS',pages=[28,59],
               meaning='Overview prose specifies ITRF to S/C; detailed table and target CDF indicate ITRF from S/C',
               remaining='Confirm active/passive convention, ordering and 0602 validity flags in a worked vector example'),
          dict(field='Maneuver_Id=2',status='UNKNOWN',pages=[28,35,59],
               meaning='Current identification code; exact value mapping delegated to AD05',
               remaining='Applicable 0602 AD05 edition, code 2 meaning, official crosswalk to 0732'),
        ], products=observations))


def fast_rows():
    rows=[]
    for product in ('GPSxNAV','MODx_SC'):
        path=R107/f'swarm_Fast_Level1b_{product}_Sat_A.json'
        data=json.loads(path.read_text())
        hits=[x for x in data['results'] if '20260721' in x['name']]
        before=[x['name'] for x in hits if '20260720T215221_20260721T03572' in x['name']]
        crosses=[x['name'] for x in hits if '20260721T035721_20260721T07042' in x['name']]
        if len(crosses)!=1 or len(before)!=1:
            raise ValueError('Expected target catalogue rows')
        rows.append(dict(product='FAST '+product, status='BLOCKED', source_SHA256=sha(path),
                         filename_ends_before_main_nominal_force=before, crosses_origin_by_filename=crosses,
                         missing='Version-specific frame/reference point, actual availability, processing usage and uncertainty. Filename coverage is not a native-state check.'))
    return rows


def main():
    cat=json.loads((EX/'diss_catalogue.json').read_text())
    native=json.loads((EX/'stac_catalogue.json').read_text())
    a=EX/'aux_download.json'
    state=aux_status(cat,json.loads(a.read_text()) if a.exists() else None)
    if state!='NOT_LISTED_IN_CHECKED_BRANCHES' or native['AUX_collection_links']:
        raise ValueError('Reassess exact product separately before issuing V119 negative receipt')
    previous=json.loads((V118/'telemetry_alignment.json').read_text())
    limits=previous['window_UTC']
    anchor=limits[1].split('.')[0]+'+00:00'
    if utc_utc(anchor)!=ORIGIN or not previous['strictly_before_origin']:
        raise ValueError('Inherited UTC cutoff mismatch')
    if not validate_span('2026-07-21T04:20:02.756Z','2026-07-21T05:52:54.757Z',anchor):
        raise ValueError('Invalid inherited main nominal-force interval')
    platform_metadata()
    candidates=fast_rows()
    candidates.extend([
      dict(product='SP3COM 0203',status='BLOCKED',has_PV=True,frame='IGc20',point='CoM',
           missing='Retrospective POD with shared inputs; no independently admitted initial covariance/release-time evidence'),
      dict(product='SP3KIN 0203',status='BLOCKED',has_PV=False,frame='IGc20',point='CoM',
           missing='Position-only actual file; common POD inputs'),
      dict(product='OPER MOD 0602',status='BLOCKED',has_PV='PRODUCT_FAMILY',frame='UNVERIFIED_FOR_EVENT',
           point='UNVERIFIED_FOR_EVENT',missing='Existing V118 HDR specifically cites this product as POD input; not independent'),
      dict(product='EDC ESA CPFv2 438790 / 439073',status='BLOCKED', admitted_state=False,
           missing='Predictions for laser tracking, not independent measurements. Public excerpts show sampled position; full six-dimensional coverage, covariance and independent estimation not verified. 439073 arrived after t0.'),
      dict(product='EDC SLR normal points 1105825 / 1105630',status='BLOCKED',
           missing='Independent range observations in two displayed passes outside primary activity, not native P/V or event logs'),
    ])
    dump(EX/'initial_state_admission.json',dict(origin_utc=ORIGIN.isoformat(), candidates=candidates,
            eligible_pre_event=0,eligible_post_event=0, FAST='BLOCKED_FRAME_REFERENCE_POINT / BLOCKED_HIGH_QUALITY_INITIAL_STATE'))
    statuses=dict(zip(REQUIREMENTS,['UNKNOWN','UNKNOWN','UNKNOWN','CONFLICTING_DIRECTIONS',
                                     'PARTIAL','BLOCKED','UNKNOWN']))
    if gate(statuses):
        raise ValueError('Negative evidence unexpectedly passed')
    dump(EX/'admission.json',dict(AUXAORBMAN_0732=state, Maneuver_Id_2='UNKNOWN',
        official_event_id='UNKNOWN', official_execution_times='UNKNOWN', actual_force='UNKNOWN',
        delta_v='UNKNOWN', fields=statuses, reconstruction='BLOCKED', propagation_runs=0,
        B4='BLOCKED_59_OF_360', formal_forecast='PAUSED_PENDING_EXTERNAL_EVIDENCE', contact_sent=False,
        inheritance_SHA256={f:sha(V118/f) for f in ('telemetry_alignment.json','com_kin_comparison.json',
                    'orbit_reference_lineage.csv','reconstruction_readiness.json')}))
    csv_out('external_evidence_requests.csv',[
        dict(item=item,owner=owner,status='OPEN',unblocks=effect)
        for item,owner,effect in [
          ('Exact 0732 object, schema, release metadata and source checksum','ESA Swarm Product Support / PDGS','Version-matched event discrimination'),
          ('Versioned AD05 code table and 0602 applicability','ESA/ESOC Flight Control and Product Support','Raw code mapping'),
          ('Commanded and executed UTC events, IDs, type, and status','ESOC Swarm Flight Control','Executed-event admission'),
          ('Actual force vector versus time, channel geometry, calibration, uncertainty','ESOC propulsion/platform team','Force history and actual delta-v'),
          ('Frame, quaternion convention and sign, validity, mass uncertainty','Swarm Product Support and platform team','Conversion of actual thrust and mass'),
          ('Qualified pre-/post-event P/V, covariance, processing and release provenance','ESOC Flight Dynamics','Reconstruction initial state and assessment'),
        ]])


if __name__=='__main__':
    main()
