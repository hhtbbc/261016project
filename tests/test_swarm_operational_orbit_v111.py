"""Chrony upstream CSV layout with sanitized values and synthetic boundary tests."""
import hashlib
import ipaddress
import unittest

from collect_swarm_trusted_inputs_v111 import ClockStepGuard, transaction_bound
from preflight_trusted_intake_v110 import assess

KERNEL = {"kernel_adjtimex_state": 0, "utc": "2026-12-11T07:00:00+00:00"}
TRACKING = "C0000201,192.0.2.1,2,1796972390.000000000,-0.001,0.09,0.06,1.2,0.01,0.2,0.020,0.003,64.0,Normal"
SOURCE = "^,*,192.0.2.1,1,6,377,4,-0.001,-0.002,0.01"
COMBINED = "^,+,192.0.2.2,2,6,377,5,-0.001,-0.002,0.01"


class TrackingTests(unittest.TestCase):
    def assess(self, tracking=TRACKING, before=SOURCE, after=SOURCE,
               kernel=KERNEL, approved=("192.0.2.1",), max_error=.1):
        return assess(tracking, before, after, KERNEL, kernel, approved, 120, max_error)

    def test_real_layout_and_system_time_offset(self):
        result = self.assess()
        self.assertAlmostEqual(result["clock_uncertainty_s"], .014)
        self.assertEqual(result["reference_age_s"], 10)
        self.assertEqual(result["reference_name"], "192.0.2.1")

    def test_missing_column_blank_or_invalid_field(self):
        fields = TRACKING.split(",")
        for broken in (fields[:1]+fields[2:], [*fields[:4], "", *fields[5:]],
                       [*fields[:4], "not-numeric", *fields[5:]], [*fields[:4], "nan", *fields[5:]]):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                self.assess(tracking=",".join(broken))

    def test_ipv6_and_named_refclock(self):
        ipv6 = "2001:db8::1"
        ref = hashlib.md5(ipaddress.ip_address(ipv6).packed, usedforsecurity=False).hexdigest()[:8]
        for identity, ref_id, source in ((ipv6, ref, SOURCE.replace("192.0.2.1", ipv6)),
                                          ("GPS0", "47505330", SOURCE.replace("^", "#").replace("192.0.2.1", "GPS0"))):
            tracking = TRACKING.replace("C0000201", ref_id).replace("192.0.2.1", identity)
            self.assertEqual(self.assess(tracking, source, source, approved=(identity,))["reference_name"], identity)

    def test_combined_identity_and_approval(self):
        sources = SOURCE+"\n"+COMBINED
        approved = ("192.0.2.1", "192.0.2.2")
        result = self.assess(before=sources, after=sources, approved=approved)
        self.assertEqual(set(result["participating_sources"]), set(approved))
        with self.assertRaisesRegex(ValueError, "approval"):
            self.assess(before=sources, after=sources)
        with self.assertRaisesRegex(ValueError, "changed"):
            self.assess(before=sources, after=SOURCE, approved=approved)
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.assess(before=sources.replace("^,+", "^,*"))

    def test_invalid_tracking_reference(self):
        for tracking in (TRACKING.replace("192.0.2.1", "wrong.example"),
                         TRACKING.replace("C0000201", "C0000202")):
            with self.assertRaisesRegex(ValueError, "reference"):
                self.assess(tracking=tracking)

    def test_zero_reach_and_stale_source(self):
        for source in (SOURCE.replace(",377,", ",0,"), SOURCE.replace(",4,", ",121,")):
            with self.assertRaisesRegex(ValueError, "stale or unreachable"):
                self.assess(before=source, after=source)

    def test_budget_kernel_and_leap_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "budget"):
            self.assess(max_error=.013)
        with self.assertRaisesRegex(ValueError, "Kernel"):
            self.assess(kernel=dict(KERNEL, kernel_adjtimex_state=5))
        with self.assertRaisesRegex(ValueError, "unsynchronized"):
            self.assess(tracking=TRACKING.replace("Normal", "Insert second"))


class ReceptionTests(unittest.TestCase):
    def test_continuous_budget_and_clock_jump(self):
        proof = dict(participating_sources={"GPS0": ("#", "*")}, reference_id="47505330",
                     chronyc_version="4.8", clock_uncertainty_s=.01, reference_age_s=5,
                     source_ages_s={"GPS0": 4})
        policy = dict(max_duration_s=30, max_age_s=120, max_error_s=.1,
                      clock_jump_tolerance_s=.001, approved_max_utc_drift_ppm=100)
        start = dict(wall_ns=0, monotonic_ns=0, monotonic_raw_ns=0)
        end = dict(wall_ns=10**9, monotonic_ns=10**9, monotonic_raw_ns=10**9)
        self.assertAlmostEqual(transaction_bound(proof, proof, start, end, policy), .011101)
        with self.assertRaisesRegex(ValueError, "Wall clock"):
            transaction_bound(proof, proof, start, dict(end, wall_ns=2*10**9), policy)
        with self.assertRaisesRegex(ValueError, "identity changed"):
            transaction_bound(proof, dict(proof, reference_id="12345678"), start, end, policy)
        with self.assertRaisesRegex(ValueError, "budget"):
            transaction_bound(proof, proof, start, end, dict(policy, max_error_s=.011))

    def test_linux_timer_guard_arms_without_changing_clock(self):
        guard = ClockStepGuard(2)
        try:
            guard.check()
        finally:
            guard.close()

    def test_pair_selection_uses_common_start_and_end(self):
        from collect_swarm_trusted_inputs_v111 import select_fast_pair

        def listing(product, ends):
            return dict(success=True, results=[
                dict(name=f"SW_FAST_{product}_1B_20261211T080000_{end}_0602.ZIP",
                     size=1000, is_dir=False) for end in ends])
        nav = listing("GPSANAV", ["20261211T120000", "20261211T140000"])
        mod = listing("MODA_SC", ["20261211T120000", "20261211T130000"])
        pair = select_fast_pair(nav, mod, set())
        self.assertTrue(all("T120000" in item["name"] for item in pair.values()))
        with self.assertRaisesRegex(ValueError, "already"):
            select_fast_pair(nav, mod, {pair["FAST_MOD"]["name"]})
