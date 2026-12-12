"""Check identity and fail-closed science admission without a propagation run."""
import hashlib
import json
from pathlib import Path
import unittest

from audit_swarm_maneuver_catalogue_v119 import EX, ROOT, TARGET, V118, target_match
from assess_swarm_maneuver_evidence_v119 import (
    ORIGIN, REQUIREMENTS, aux_status, gate, utc_utc, validate_span, verify_sha,
)
from orbit.frames import gps_calendar_to_time


class ExternalEvidenceTests(unittest.TestCase):
    def test_exact_product_version_only(self):
        self.assertTrue(target_match(TARGET))
        self.assertTrue(target_match(TARGET+'.ZIP'))
        for wrong in (TARGET.replace('0732','0731'), TARGET+'1.ZIP', TARGET+'-copy'):
            self.assertFalse(target_match(wrong))

    def test_listing_never_means_download_or_decoding(self):
        exact={'queried':[{'status':'MATCH_LISTED','exact_matches':[{'name':TARGET+'.ZIP'}]}]}
        self.assertEqual(aux_status(exact),'LISTED_NOT_ADMITTED')
        self.assertEqual(aux_status(exact,{'identity_status':'AWAITING_NATIVE_METADATA'}),'LISTED_NOT_ADMITTED')
        self.assertEqual(aux_status({'queried':[{'status':'QUERY_FAILED'}]}),'NOT_LISTED_IN_CHECKED_BRANCHES')

    def test_gate_requires_every_verified_state(self):
        ready=dict.fromkeys(REQUIREMENTS,'VERIFIED')
        self.assertTrue(gate(ready))
        self.assertFalse(gate({}))
        for marker in ('UNKNOWN','NOT_FOUND','NOT_LISTED','BLOCKED','PARTIAL',True,None):
            self.assertFalse(gate(dict(ready,qualified_pre_state=marker)))

    def test_original_cutoff_and_explicit_utc(self):
        self.assertEqual(utc_utc('2026-07-21T06:00:02Z'),ORIGIN)
        for stamp in ('2026-07-21T06:00:02','2026-07-21T14:00:02+08:00'):
            with self.assertRaisesRegex(ValueError,'Explicit UTC'):
                utc_utc(stamp)
        self.assertTrue(validate_span('2026-07-21T04:20:02.756Z','2026-07-21T05:52:54.757Z',ORIGIN.isoformat()))
        self.assertFalse(validate_span('2026-07-21T04:20:02.756Z',ORIGIN.isoformat(),ORIGIN.isoformat()))

    def test_reference_gps_label_matches_inherited_anchor(self):
        actual=gps_calendar_to_time(['2026-07-21T06:00:20']).utc
        self.assertEqual(actual[0].isot,'2026-07-21T06:00:02.000')

    def test_inherited_evidence_sha(self):
        file=V118/'telemetry_alignment.json'
        expected=hashlib.sha256(file.read_bytes()).hexdigest()
        self.assertEqual(verify_sha(file,expected),expected)
        with self.assertRaisesRegex(ValueError,'SHA mismatch'):
            verify_sha(file,'0'*64)

    def test_observed_nominal_field_or_attitude_is_not_realized_force(self):
        meta=json.loads((EX/'field_definition_review.json').read_text())
        fields={x['field']:x for x in meta['fields']}
        self.assertEqual(fields['f_thr']['status'],'NOMINAL_ONLY')
        self.assertEqual(fields['q']['status'],'CONFLICTING_DIRECTIONS')
        self.assertEqual(fields['Maneuver_Id=2']['status'],'UNKNOWN')
        result=json.loads((EX/'admission.json').read_text())
        self.assertEqual(result['delta_v'],'UNKNOWN')
        self.assertEqual(result['propagation_runs'],0)
