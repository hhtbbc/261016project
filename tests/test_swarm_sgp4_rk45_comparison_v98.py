from types import SimpleNamespace
from unittest import TestCase

import numpy as np
from astropy.time import Time

from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from run_swarm_sgp4_rk45_comparison_v98 import select_tle


class ComparisonTest(TestCase):
    def test_select_strictly_before_and_latest(self):
        epoch = Time('2023-03-24T06:59:52')
        records = [SimpleNamespace(epoch=Time(value), publication_time=None) for value in (
            '2023-03-24T07:00:00', '2023-03-24T06:59:52', '2023-03-24T04:00:00', '2023-03-23')]
        assert select_tle(records, epoch) is records[2]
        with self.assertRaisesRegex(ValueError, 'No pre-start'):
            select_tle(records[:2], epoch)

    def test_signed_rac_against_analytic_axes(self):
        error, speed, rac = residuals(np.array([[9, -2, 2, 0, 3, -4]]),
                                     np.array([[10, 0, 0]]), np.array([[0, 0, -4]]))
        np.testing.assert_allclose(error, [3])
        np.testing.assert_allclose(speed, [3])
        np.testing.assert_allclose(rac, [[-1, -2, -2]])
