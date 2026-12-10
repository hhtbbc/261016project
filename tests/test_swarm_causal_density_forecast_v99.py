from unittest import TestCase
from unittest.mock import patch

import numpy as np

from atmosphere.swarm_causal_density_forecast import PhaseForecast, cyclic_difference, extrapolate
from run_swarm_causal_density_forecast_v99 import history


class CausalDensityTest(TestCase):
    def test_formula_family_and_actual_time(self):
        np.testing.assert_allclose(extrapolate(2., 4., 75., 30.), [4., 9., 4*2**2.5])
        self.assertTrue(np.isnan(extrapolate(4., 1., 60., 30.)[1]))

    def test_wrap_and_spatial_gate(self):
        np.testing.assert_allclose(cyclic_difference(np.array([179, 23.9]), np.array([-179, .1]), np.array([360, 24])), [-2, -.2])
        mapping = PhaseForecast(np.arange(-210,0,30), np.ones(7),
                                np.tile([0.,179.,450000.,23.9],(7,1)), np.zeros(7),
                                np.arange(7), 90.)
        density, audit = mapping.query(15, np.array([0.,-179.,450000.,.1]))
        np.testing.assert_allclose(density, [1,1,1])
        self.assertEqual(audit['dt_hist_s'],90)
        self.assertEqual(audit['dt_pred_s'],90)
        bad, audit = mapping.query(15, np.array([0.,100.,450000.,.1]))
        self.assertTrue(np.isnan(bad).all())
        self.assertEqual(audit['recent']['reason'],'SPATIAL_SUPPORT')

    def test_no_invalid_interpolation_or_future(self):
        flags = np.zeros(7)
        flags[4] = 1
        inputs = (np.arange(-210,0,30), np.ones(7), np.zeros((7,4)), flags, np.arange(7), 90.)
        mapping = PhaseForecast(*inputs)
        density, audit = mapping.query(15, np.zeros(4))
        self.assertTrue(np.isnan(density).all())
        self.assertEqual(audit['recent']['reason'],'INVALID_SOURCE')
        with self.assertRaises(ValueError):
            PhaseForecast(inputs[0]+30, *inputs[1:])

    @patch('run_swarm_causal_density_forecast_v99.cdflib.CDF')
    @patch('run_swarm_causal_density_forecast_v99.read_window')
    def test_history_only_and_future_poison(self, read, cdf):
        data = np.ones(2880)
        metadata = {'latitude':'deg','longitude':'deg','altitude':'m','local_solar_time':'h'}
        reader = cdf.return_value.__enter__.return_value
        reader.varattsget.side_effect = lambda name: {'UNITS': metadata.get(name)}
        def read_meta(name, *, startrec, endrec):
            self.assertEqual((startrec,endrec),(480,839))
            self.assertIn(name, set(metadata)|{'validity_flag'})
            return np.zeros(360)
        def read_density(reader, path, date, first, stop):
            self.assertEqual((first,stop),(480,840))
            return data[first:stop], []
        reader.varget.side_effect = read_meta
        read.side_effect = read_density
        before = history('2023-03-24', None)[1].copy()
        data[840:] = np.nan
        after = history('2023-03-24', None)[1]
        np.testing.assert_array_equal(before,after)
