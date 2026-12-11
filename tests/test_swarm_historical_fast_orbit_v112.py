"""Targeted V112 protocol and scoring tests without six-hour reruns."""
from datetime import timedelta, timezone
import unittest

from astropy.time import Time
import numpy as np

from analyze_swarm_historical_fast_orbit_v112 import gain
from analyze_swarm_density_orbit_replay_v96 import metrics
from run_swarm_historical_fast_orbit_v112 import EX, RAW, ROOT, SECONDS, archive_records, core, parse_tle, reference_grid, weather


class HistoricalProtocolTests(unittest.TestCase):
    def test_native_grid_and_weather_on_frozen_day(self):
        if not (RAW/'Fobs.json').exists():
            self.skipTest('Local historical payload not distributed')
        config=core.read_json(EX/'experiment_config.json')
        epoch=Time(config['t0'],scale='utc')
        day=epoch.to_datetime(timezone=timezone.utc).date()
        fobs=weather('Fobs')
        self.assertEqual(reference_grid(ROOT/config['reference'],epoch)['matched_epochs'],361)
        self.assertAlmostEqual(config['frozen_driver']['f107a_centered81'],
                               np.mean([fobs[(day+timedelta(days=i)).isoformat()] for i in range(-40,41)]))
        self.assertEqual(len(config['frozen_driver']['ap']),7)

    def test_selected_tle_is_pre_origin_and_no_fast_initialization(self):
        if not (RAW/'tle_remaining_satchecker.json').exists():
            self.skipTest('Local historical archive not distributed')
        config=core.read_json(EX/'experiment_config.json')
        epoch=Time(config['t0'],scale='utc')
        records=[r for r,_,_ in archive_records() if 0 <= (epoch-r.epoch).sec <= 3*86400]
        selected=parse_tle(*config['TLE']['lines']).epoch
        self.assertEqual(selected,max(r.epoch for r in records))
        self.assertTrue(all(config['groups'][i].startswith('BLOCKED') for i in ('B1','B2')))
        self.assertEqual(config['groups']['B4'],'NOT_RUN')

    def test_cumulative_metrics_are_distinct_from_terminal_and_gain_sign(self):
        err=SECONDS/60
        rac=np.column_stack([err*0,err,err*0])
        rows=metrics('fixture','B0','RK45',SECONDS,err,err*0,rac)
        self.assertEqual([r['n'] for r in rows],[61,181,361])
        self.assertAlmostEqual(rows[-1]['RMS_m'],np.sqrt(np.mean(err**2)))
        self.assertEqual(rows[-1]['terminal_m'],360)
        self.assertEqual(gain(10,9),10)
        self.assertEqual(gain(10,11),-10)
