"""V92 time and termination guards; no observation density reads."""
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch
import hashlib

import numpy as np
from astropy.time import Time

import run_end_to_end_orbit_v92 as run
from analyze_end_to_end_orbit_v91 import csv


class V92Guards(TestCase):
    def setUp(self):
        self.cutoff = np.datetime64(run.START,'ns')
        context = patch.multiple(run.v91, DAY=run.DAY, CDF=run.CDF)
        context.start()
        self.addCleanup(context.stop)

    def test_reject_other_date_before_fetch(self):
        with patch.object(run.v91,'DAY','2023-01-04'), patch.object(run,'ORIGINAL_SLICE') as fetch:
            with self.assertRaisesRegex(ValueError,'date'):
                run.read_observations(run.HIST,self.cutoff,[],stage='history',cutoff=self.cutoff)
            fetch.assert_not_called()

    def test_reject_future_bound_before_fetch(self):
        with patch.object(run,'ORIGINAL_SLICE') as fetch:
            with self.assertRaisesRegex(ValueError,'historical interval'):
                run.read_observations(run.HIST,self.cutoff+np.timedelta64(30,'s'),[],
                                      stage='history',cutoff=self.cutoff)
            fetch.assert_not_called()

    def test_freeze_rejects_missing_or_changed_identity(self):
        freeze=run.EX/'frozen_calibration_parameters.json'
        end=np.datetime64(run.END,'ns')
        with patch.object(run,'ORIGINAL_SLICE') as fetch:
            with self.assertRaisesRegex(ValueError,'receipt'):
                run.read_observations(self.cutoff,end,[],stage='evaluation',cutoff=self.cutoff)
            with patch.object(run.v91,'load',return_value={'sha256':'original'}), \
                 patch.object(run.v91,'sha',return_value='mutated'):
                with self.assertRaisesRegex(ValueError,'identity'):
                    run.read_observations(self.cutoff,end,[],stage='evaluation',cutoff=self.cutoff,
                                          freeze_path=freeze)
            fetch.assert_not_called()

    def test_exact_history_ids(self):
        with patch.object(run,'ORIGINAL_SLICE',return_value=(np.arange(120,840),None,None)):
            rows=run.read_observations(run.HIST,self.cutoff,[],stage='history',cutoff=self.cutoff)
            np.testing.assert_array_equal(rows[0],np.arange(120,840))
        with patch.object(run,'ORIGINAL_SLICE',return_value=(np.arange(121,841),None,None)):
            with self.assertRaises(AssertionError):
                run.read_observations(run.HIST,self.cutoff,[],stage='history',cutoff=self.cutoff)

    def test_real_sp3_time_and_preregistered_initial_hash(self):
        run.v91.configure_time_data()
        self.assertEqual(run.v91.sha(run.SP3),run.SP3_SHA)
        orbit=run.v91.load_sp3_reference([run.SP3])
        index=np.flatnonzero(orbit.times<Time(run.DAY+'T07:00:00',scale='utc'))[-1]
        self.assertEqual(orbit.times[index].isot,run.START)
        self.assertEqual(len(orbit.times),8640)
        position,velocity=run.v91.transform_state(
            orbit.positions_m[index:index+1],orbit.velocities_m_s[index:index+1],
            orbit.times[index:index+1],'ITRS','GCRS')
        digest=hashlib.sha256(np.r_[position[0],velocity[0]].astype('<f8').tobytes()).hexdigest()
        self.assertEqual(digest,run.v91.load(run.EX/'common_initial_state_receipt.json')['initial_vector_SHA256'])

    def test_model_hashes_are_preserved(self):
        fresh, _, _ = run.register_assets()
        frozen={(x['path'],x['sha256']) for x in csv(run.EX/'source_asset_manifest.csv')}
        self.assertEqual(frozen,{(x['path'],x['sha256']) for x in fresh})

    def test_density_failure_stops_after_first_rhs(self):
        epoch=Time(run.START,scale='utc')
        calls=[]

        def reject(query):
            calls.append(query.utc.isot)
            raise ValueError('test: outside density domain')

        api=SimpleNamespace(density_kg_m3=reject)
        run.v91.configure_time_data()
        frame=run.v91.EarthFixedFrame(epoch)
        state=np.array([7000000.,0,0,0,7500.,0])
        arc,diagnostic=run.v91.run_arc('B',api,1.,state,lambda *args: np.zeros(3),frame,
            np.array([0,60]),run.v91.load(run.SHARED)['numerics_tight'],lambda:None)
        self.assertIsNone(arc)
        self.assertEqual(len(calls),1)
        self.assertEqual(diagnostic['rejected']['reason'],'test: outside density domain')
        self.assertEqual(diagnostic['successful_queries_before_failure'],0)


if __name__=='__main__':
    main(verbosity=2)
