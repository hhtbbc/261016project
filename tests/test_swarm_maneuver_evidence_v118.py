"""V118 regression tests for the paths admitted by real evidence."""
import hashlib
import json
import unittest
from zipfile import ZipFile

import numpy as np

from acquire_swarm_aux_orbman_v118 import AUX, EX, RAW, parse_catalog
from analyze_swarm_orbman_v118 import align_seconds, check_product, V117
from audit_swarm_orbit_reference_lineage_v118 import exact_match, header, utc_grid, gps_calendar_to_time
from analyze_swarm_maneuver_reconstruction_readiness_v118 import REQUIRED, passes_gate


class ManeuverEvidenceTests(unittest.TestCase):
    def test_archive_requires_exact_day_and_type(self):
        name='SW_OPER_SP3AKIN_2__20260720T235942_20260721T235942_0203.ZIP'
        other='SW_OPER_SP3AKIN_2__20260721T235942_20260722T235942_0203.ZIP'
        rows=[{'name':name},{'name':other},{'name':name.replace('KIN','VAL')}]
        self.assertEqual(parse_catalog(json.dumps({'success':True,'results':rows}), 'SP3AKIN'), rows[:1])
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            parse_catalog(json.dumps({'success':True,'more':True,'results':rows}),'SP3AKIN')

    def test_raw_sources_integrity_and_product_version(self):
        receipt=json.loads((V117/'platform_download.json').read_text())
        self.assertTrue(check_product(receipt['STRAATT']).is_file())
        with self.assertRaisesRegex(ValueError,'version'):
            check_product(receipt['STRAATT'],'0732')
        sources=json.loads((EX/'acquisition.json').read_text())
        for key in ('SP3AKIN','SP3AVAL'):
            rec=sources[key]
            path=RAW/rec['matches'][0]['name']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),rec['download']['SHA256'])
            with ZipFile(path) as z:
                self.assertIsNone(z.testzip())

    def test_strict_original_utc_cutoff(self):
        t=np.datetime64('2026-07-21T06:00:00','ns')
        att=t+np.arange(3)*np.timedelta64(1,'s')
        sc=att[:2]+np.timedelta64(756,'ms')
        i,offset,good=align_seconds(sc,att)
        np.testing.assert_array_equal(i,[1,2])
        np.testing.assert_allclose(offset,[.244,.244])
        np.testing.assert_array_equal(good,[True,False])

    def test_exact_kin_pair_does_not_fill_gap(self):
        t=np.datetime64('2026-07-21T05:00:02','ns')
        both,i,j=exact_match(t+np.arange(3)*np.timedelta64(10,'s'), t+np.array([-1,1,10])*np.timedelta64(1,'s'))
        np.testing.assert_array_equal(both,[t+np.timedelta64(10,'s')])
        np.testing.assert_array_equal(i,[1])
        np.testing.assert_array_equal(j,[2])

    def test_gps_calendar_anchor_keeps_integer_UTC_second(self):
        gps=['2026-07-21T05:00:20']
        utc=utc_grid(gps,gps_calendar_to_time(gps))
        np.testing.assert_array_equal(utc,[np.datetime64('2026-07-21T05:00:02','ns')])

    def test_unknown_code_and_impulse_gate(self):
        evidence=json.loads((EX/'telemetry_alignment.json').read_text())
        self.assertEqual(evidence['auxiliary_reference'],AUX)
        self.assertEqual(evidence['code_2_mapping'],'UNKNOWN')
        self.assertEqual(evidence['actual_delta_v'],'UNKNOWN')
        passed=dict.fromkeys(REQUIRED,'VERIFIED')
        self.assertTrue(passes_gate(passed))
        for field in REQUIRED:
            self.assertFalse(passes_gate(dict(passed,**{field:'UNKNOWN'})))

    def test_lineage_matches_all_four_hdr_inputs(self):
        d=json.loads((EX/'reference_headers.json').read_text())
        uri=next(RAW.glob('*SP3AKIN*.HDR'))
        self.assertEqual(header(uri,'SP3AKIN')['raw_inputs'],d['identical_input_names'])
        self.assertEqual(len(d['identical_input_names']),4)
