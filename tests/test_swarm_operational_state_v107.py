"""Asset-backed checks for the bounded V107 admission decisions."""
import unittest

from astropy.time import Time, TimeDelta
import numpy as np

from audit_swarm_operational_sources_v107 import EX, RAW
from evaluation.orbit_data import load_sp3_reference
from orbit.frames import configure_time_data
from run_swarm_high_degree_gravity_v105 import prior


class V107AuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (EX/"initial_state_receipts.json").is_file():
            raise unittest.SkipTest("V107 audit assets unavailable")
        configure_time_data()
        cls.receipts=prior.read_json(EX/"initial_state_receipts.json")

    def test_distinguishes_availability_and_native_time(self):
        for window in self.receipts.values():
            cutoff=Time(window["t0_UTC"],scale="utc")
            for receipt in window["initials"].values():
                self.assertIsNone(receipt["publication_UTC"])
                self.assertIsNone(receipt["GCRS_state"])
                age=(cutoff-Time(receipt["native_UTC"],scale="utc")).sec
                self.assertLessEqual(age,43200)
                self.assertAlmostEqual(receipt["age_s"],age,places=6)

    def test_evaluation_epochs_resolve_with_microsecond_tolerance(self):
        archives=prior.read_json(EX/"product_acquisition.json")
        for day,window in self.receipts.items():
            member=archives[day+"/SP3COM"]["members"][".sp3"]
            series=load_sp3_reference([RAW/member["name"]])
            times=Time(window["t0_UTC"],scale="utc")+TimeDelta(np.arange(361)*60,format="sec")
            exact=series.take_exact(times,tolerance_s=1e-6)
            self.assertEqual(len(exact.times),361)
            self.assertEqual(series.frame,"IGc20")

    def test_missing_gfz_driver_not_replaced(self):
        for window in self.receipts.values():
            self.assertEqual(window["driver"]["status"],"DRIVER_GATE_FAILED")
            self.assertIn("2026-05-09",window["driver"]["reason"])
