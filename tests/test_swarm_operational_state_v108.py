"""Origin-causality, gap rejection, group freeze and full-vector frame regression."""
from dataclasses import replace
from datetime import datetime,timedelta,timezone
import unittest

from astropy.time import Time
import numpy as np

from atmosphere.causal_msis_drivers import (BIN, DAY, CONVENTION, DriverRecord,
                                             FrozenOperationalDrivers,digest,bucket)
from orbit.frames import configure_time_data,transform_state
from orbit.operational_initial_state import InitialStateReceipt, freeze_initial_states

T0=datetime(2023,3,24,22,37,tzinfo=timezone.utc)
SHA="a"*64


def samples():
    output=[]
    for k,start,count,step in (("Fobs",bucket(T0,"Fobs")-40*DAY,82,DAY),
                               ("Ap",bucket(T0,"Ap"),2,DAY),
                               ("ap",bucket(T0,"ap")-19*BIN,22,BIN)):
        for i in range(count):
            left=start+i*step
            right=left+step
            observed=right+timedelta(minutes=5)<=T0
            issued=right+timedelta(minutes=1) if observed else min(left, T0-timedelta(minutes=6))
            received=issued+timedelta(seconds=10)
            value=100+i if k=="Fobs" else 1+i
            output.append(DriverRecord(k,CONVENTION[k],left,right,value,
                "OBSERVED" if observed else "OFFICIAL_FORECAST",issued,received,"SYNTHETIC","test",SHA,
                clock_uncertainty_s=.1,clock_source="SYNTHETIC",clock_receipt_sha256=SHA))
    return output


class CausalTests(unittest.TestCase):
    def test_every_query_minute_and_cross_midnight(self):
        records=samples()
        obj=FrozenOperationalDrivers(T0,records)
        for i in range(361):
            t=T0+timedelta(minutes=i)
            value=obj.at(t)
            k=int((bucket(t,"ap")-bucket(T0,"ap"))/BIN)
            self.assertEqual(value.ap,(1+(t.day!=T0.day),20+k,19+k,18+k,17+k,12.5+k,4.5+k))
            self.assertEqual(value.f107_previous_day,139+(t.day!=T0.day))
            self.assertEqual(value.f107a_centered81,140+(t.day!=T0.day))
        self.assertEqual(digest(obj.manifest()),obj.sha256)

    def test_missing_future_slot_and_query_outside_span(self):
        records=samples()
        with self.assertRaisesRegex(ValueError,"Missing"):
            FrozenOperationalDrivers(T0,records[:-1])
        obj=FrozenOperationalDrivers(T0,records)
        with self.assertRaisesRegex(ValueError,"outside"):
            obj.at(T0+timedelta(hours=6,microseconds=1))

    def test_late_revisions_do_not_mutate_frozen_schedule(self):
        records=samples()
        future=records[-1]
        legitimate=FrozenOperationalDrivers(T0,records)
        late=replace(future,value=99.,received=T0+timedelta(seconds=1))
        alternate=FrozenOperationalDrivers(T0,records+[late])
        self.assertEqual(legitimate.sha256,alternate.sha256)
        self.assertEqual(legitimate.at(T0+timedelta(hours=6)),alternate.at(T0+timedelta(hours=6)))
        with self.assertRaisesRegex(ValueError,"Missing"):
            FrozenOperationalDrivers(T0,records[:-1]+[late])

    def test_no_future_observation_adjusted_flux_kp_or_sentinel(self):
        current=samples()[-2]
        with self.assertRaisesRegex(ValueError,"completion"):
            replace(current,category="OBSERVED")
        with self.assertRaisesRegex(ValueError,"convention"):
            replace(current,convention="KP")
        with self.assertRaisesRegex(ValueError,"convention"):
            replace(samples()[0],convention="FADJ_SFU")
        with self.assertRaisesRegex(ValueError,"Missing"):
            replace(current,value=-1)

    def test_version_zero_backend_accepts_only_the_frozen_timeline(self):
        from run_swarm_density_orbit_replay_v95 import Msise00Provider
        driver=FrozenOperationalDrivers(T0,samples())
        provider=Msise00Provider(driver)
        times=Time([T0,T0+timedelta(hours=1,minutes=23),T0+timedelta(hours=6)])
        density=provider.query_batch(times,[10.,10.,10.],[45.,45.,45.],[460000.]*3)
        self.assertEqual(provider.version,"0")
        self.assertTrue(all(np.isfinite(row.rho_kg_m3) and row.rho_kg_m3>0 for row in density))
        self.assertTrue(all("OPERATIONAL_CAUSAL" in row.drivers.provenance for row in density))

    def test_bounded_aging_window_requires_additional_bins(self):
        with self.assertRaisesRegex(ValueError,"Missing"):
            FrozenOperationalDrivers(T0,samples(),earlier_start=T0-timedelta(hours=4))
        with self.assertRaisesRegex(ValueError,"twelve"):
            FrozenOperationalDrivers(T0,samples(),earlier_start=T0-timedelta(hours=13))


class FreezeTests(unittest.TestCase):
    def states(self):
        state=InitialStateReceipt("TLE",SHA,(T0-BIN/3).isoformat(),(T0-BIN).isoformat(),.1,
            (T0-BIN).isoformat(),T0.isoformat(),(7e6,0.,0.,0.,7400.,0.),"CoM",SHA,SHA)
        return dict(B0=state,B1=replace(state,product="GPSxNAV"),B2=replace(state,product="FAST_MOD"),B3=state)

    def freeze(self, states):
        return freeze_initial_states(T0,states,config_sha256=SHA,driver_sha256=SHA)

    def test_freeze_commits_config_driver_and_shared_tle(self):
        inputs=self.states()
        result=self.freeze(inputs)
        self.assertEqual(result["freeze_sha256"],digest({k:v for k,v in result.items() if k!="freeze_sha256"}))
        self.assertEqual(result["groups"]["B0"],result["groups"]["B3"])
        with self.assertRaisesRegex(ValueError,"exactly"):
            self.freeze(dict(inputs,B3=replace(inputs["B3"],asset_sha256="b"*64)))

    def test_no_missing_clock_no_past_proof_or_reference_point(self):
        inputs=self.states()
        for changes in (dict(clock_uncertainty_s=None),dict(received_utc=T0.isoformat()),
                        dict(reference_point="UNKNOWN"),dict(native_epoch_utc=(T0+DAY).isoformat()),
                        dict(native_epoch_utc=(T0-timedelta(minutes=1)).isoformat())):
            with self.assertRaises(ValueError):
                self.freeze(dict(inputs,B1=replace(inputs["B1"],**changes)))

    def test_velocity_roundtrip_and_earth_rotation_term(self):
        configure_time_data()
        epoch=Time([T0])
        p=np.array([[7e6,20.,30.]])
        v=np.zeros((1,3))
        r,w=transform_state(p,v,epoch,"ITRS","GCRS")
        self.assertGreater(np.linalg.norm(w),490.)
        pp,vv=transform_state(r,w,epoch,"GCRS","ITRS")
        np.testing.assert_allclose(pp,p,rtol=0,atol=1e-7)
        np.testing.assert_allclose(vv,v,rtol=0,atol=1e-7)
