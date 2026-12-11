"""V110 causal cutoff, official lookup regression and host preflight checks."""
import csv
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import unittest

from atmosphere.causal_msis_drivers import FrozenOperationalDrivers
from atmosphere.trusted_intake import availability_upper_bound, check_origin_margin, input_receipt
from audit_swarm_operational_orbit_v109 import ap_table
from preflight_trusted_intake_v110 import assess
from test_swarm_operational_state_v108 import T0, samples

ROOT = Path(__file__).resolve().parents[1]


class CausalityTests(unittest.TestCase):
    def test_issue_at_start_is_valid_but_inside_or_after_is_invalid(self):
        forecast = samples()[-1]
        self.assertEqual(replace(forecast, issued=forecast.start, received=forecast.start).issued,
                         forecast.start)
        for issue in (forecast.start + timedelta(seconds=1), forecast.end + timedelta(seconds=1)):
            with self.subTest(issue=issue), self.assertRaisesRegex(ValueError, "complete bucket"):
                replace(forecast, issued=issue, received=issue)

    def test_uncertainty_cannot_be_missing_or_cross_cutoff(self):
        records = samples()
        forecast = records[-1]
        for changes in ({"received": T0 + timedelta(seconds=1)},
                        {"received": T0 - timedelta(milliseconds=50)},
                        {"clock_uncertainty_s": None}, {"clock_uncertainty_s": float("nan")},
                        {"clock_receipt_sha256": None}, {"clock_source": None}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "Missing"):
                FrozenOperationalDrivers(T0, [*records[:-1], replace(forecast, **changes)])
        accepted = replace(forecast, received=T0 - timedelta(milliseconds=100))
        self.assertEqual(accepted.availability_upper_bound, T0)
        self.assertEqual(accepted.serialized()["trusted_availability_upper_bound"], T0.isoformat())
        FrozenOperationalDrivers(T0, [*records[:-1], accepted])

    def test_origin_safety_margin_and_outward_rounding(self):
        self.assertEqual(availability_upper_bound(T0, .0000001), T0+timedelta(microseconds=1))
        cutoff = T0-timedelta(seconds=60)
        check_origin_margin(T0, [cutoff])
        for bound in (None, cutoff + timedelta(microseconds=1)):
            with self.assertRaises(ValueError):
                check_origin_margin(T0, [bound])

    def test_input_receipt_retains_source_and_http_metadata(self):
        fields = dict(issue_utc=T0, request_start_utc=T0, received_utc=T0,
                      clock_uncertainty_s=.1, clock_source="SYNTHETIC",
                      clock_receipt_sha256="a"*64, payload_sha256="b"*64,
                      version="test", valid_start_utc=T0, valid_end_utc=T0+timedelta(days=1),
                      response_headers=[("Date", "untrusted transport metadata")])
        receipt = input_receipt(**fields)
        self.assertEqual(receipt["trusted_availability_upper_bound"],
                         (T0+timedelta(milliseconds=100)).isoformat())
        self.assertEqual(receipt["response_headers"], fields["response_headers"])
        with self.assertRaises(ValueError):
            input_receipt(**dict(fields, issue_utc=T0+timedelta(seconds=1)))

    def test_all_noaa_thirds_and_archived_partial_bucket(self):
        table_file = ROOT / "data/raw/swarm_operational_orbit_v109/kp_ap.html"
        expected = (0, 2, 3, 4, 5, 6, 7, 9, 12, 15, 18, 22, 27, 32, 39, 48, 56, 67,
                    80, 94, 111, 132, 154, 179, 207, 236, 300, 400)
        # Use the archived authority bytes when present, with an offline fixture for clean clones.
        fixture = "\n".join("ap = " + " ".join(map(str, part))
                            for part in (expected[:14], expected[14:]))
        mapping = ap_table(table_file.read_text() if table_file.is_file() else fixture)
        self.assertEqual(len(mapping), 28)
        self.assertEqual(tuple(mapping[f"{n / 3:.2f}"] for n in range(28)), expected)
        with (ROOT / "results/swarm_operational_orbit_v109/kp_ap_crosswalk.csv").open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(row["complete_bucket_after_issue"] == "True" for row in rows), 23)
        self.assertLess(rows[0]["start_utc"], rows[0]["issue_utc"])
        for row in rows:
            self.assertEqual(int(row["ap"]), mapping[row["kp"]])
            self.assertEqual(row["operationally_admitted"], "False")


class ClockPreflightTests(unittest.TestCase):
    def test_bound_and_refusal(self):
        sources = "^,*,192.0.2.1,1,6,377,4,0,0,0\n"
        tracking = f"C0000201,192.0.2.1,2,{T0.timestamp()-15},-0.001,0,0.001,1,0,0.2,0.02,0.003,64,Normal\n"
        after = {"kernel_adjtimex_state": 0, "utc": T0.isoformat()}
        bounded = assess(tracking, sources, sources, after, after, ["192.0.2.1"], 120, 0.1)
        self.assertAlmostEqual(bounded["clock_uncertainty_s"], .014)
        for final, approved, budget in ((dict(after, kernel_adjtimex_state=5), ["192.0.2.1"], .1),
                                         (after, [], .1), (after, ["192.0.2.1"], .001)):
            with self.assertRaises(ValueError):
                assess(tracking, sources, sources, after, final, approved, 120, budget)
