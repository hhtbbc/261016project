"""Analytic V90 checks with no observational or model arrays."""
from datetime import datetime, timedelta, timezone
import math
import unittest
from unittest.mock import patch

import numpy as np

from evaluation.native_forecast_v90 import (History, LAT, LEADS, METHODS, SHAPE,
    SYNTHETIC, density, evaluate_event, macro_log_rmse, predict)
from scripts.evaluate_locked_events_v64 import score

CUTOFF = datetime(2022, 6, 21, 12, tzinfo=timezone.utc)
EVENT = 'synthetic:2022-engineering'
OFFSETS = frozenset((-3, -2, -1, -23, -21, -18))


def fixture(function, event=EVENT, cutoff=CUTOFF, allowed=OFFSETS, role=SYNTHETIC):
    calls = []
    def loader(event_id, utc):
        if event_id != event:
            raise AssertionError('Cross-event read')
        offset = (utc - cutoff) / timedelta(hours=1)
        calls.append(offset)
        return np.broadcast_to(function(offset), SHAPE), 'kg/m3'
    return History(cutoff, event, role, allowed, loader), calls


class ForecastTests(unittest.TestCase):
    def test_constant_all_methods(self):
        historical, _ = fixture(lambda _: 2e-10)
        forecasts, missing = predict(historical)
        self.assertFalse(missing)
        for method in METHODS:
            for lead in LEADS:
                np.testing.assert_allclose(forecasts[method][lead], 2e-10, rtol=5e-15, atol=0)

    def test_linear_elapsed(self):
        historical, _ = fixture(lambda h: (30 + h) * 1e-12)
        predictions, _ = predict(historical)
        for lead in LEADS:
            np.testing.assert_allclose(predictions['TwoFrameLinear'][lead], (30 + lead)*1e-12, rtol=1e-14, atol=0)

    def test_exponential_elapsed_and_fixed_tau(self):
        historical, _ = fixture(lambda h: 1e-12 * math.exp(h/10))
        p, _ = predict(historical)
        for lead in LEADS:
            for name, exponent in (
                ('LogLinear', lead/10),
                ('LT-AlignedDampedTrend', -.1+.3*(1-math.exp(-(lead+1)/3))),
            ):
                np.testing.assert_allclose(p[name][lead], 1e-12*math.exp(exponent), rtol=3e-14, atol=0)

    def test_eastward_periodic_index_and_local_time(self):
        historical, _ = fixture(lambda h: 1 + (np.arange(72) + int(3*h)) % 72)
        p, _ = predict(historical)
        for lead in LEADS:
            expected = [1 + (j + 3*lead) % 72 for j in range(72)]
            np.testing.assert_array_equal(p['LocalTimePersistence'][lead][0, 0], expected)
            np.testing.assert_allclose(p['LT-AlignedDampedTrend'][lead][0, 0], expected)

    def test_daily_history_24_hours(self):
        historical, calls = fixture(lambda h: 2 + math.sin(2*math.pi*h/24))
        p, _ = predict(historical)
        for lead in LEADS:
            self.assertEqual(p['DailyPersistence'][lead][0,0,0], 2+math.sin(2*math.pi*(lead-24)/24))
            self.assertIn(lead-24, calls)

    def test_missing_authorized_daily_frame(self):
        def value(h):
            if h == -21:
                raise KeyError(h)
            return 1
        history, _ = fixture(value)
        p, missing = predict(history)
        self.assertTrue(np.isnan(p['DailyPersistence'][3]).all())
        self.assertEqual(missing, {('DailyPersistence', 3): 'AUTHORIZED_DAILY_FRAME_MISSING'})

    def test_missing_required_frame_raises(self):
        def value(h):
            if h == -2:
                raise KeyError(h)
            return 1
        with self.assertRaises(KeyError):
            predict(fixture(value)[0])

    def test_bad_unit_and_values(self):
        field = np.full(SHAPE, 1e-13)
        field[0,0,:4] = [0,-1,np.nan,np.inf]
        result = density(field, 'g/cm3')
        self.assertTrue(np.isnan(result[0,0,:4]).all())
        self.assertAlmostEqual(result[0,0,4],1e-10)
        with self.assertRaises(ValueError):
            density(field, 'm')

    def test_overflow_visible(self):
        p, _ = predict(fixture(lambda h: 1e307 if h == -1 else 1e-307)[0])
        self.assertTrue(np.isinf(p['LogLinear'][6]).all())

    def test_whitelist_and_roles_fail_before_loader(self):
        for allowed, role in [(OFFSETS - {-21}, SYNTHETIC), (OFFSETS, 'LOCKED_TEST'),
                              (OFFSETS - {-2}, SYNTHETIC)]:
            history, calls = fixture(lambda _: 1, allowed=allowed, role=role)
            with self.assertRaises(PermissionError):
                predict(history)
            self.assertFalse(calls)
        history, calls = fixture(lambda _: 1, allowed=OFFSETS | {0, 1})
        for h in (0, 1, -24):
            with self.assertRaises(PermissionError):
                history.read(h)
        self.assertFalse(calls)

    def test_future_poison_and_real_scoring_gate(self):
        values = {h: 30+h for h in (*OFFSETS,*LEADS)}
        historical, calls = fixture(values.__getitem__)
        before, _ = predict(historical)
        for h in LEADS:
            values[h] = float('nan')
        after, _ = predict(historical)
        self.assertEqual(set(calls), OFFSETS)
        for method in METHODS:
            for lead in LEADS:
                np.testing.assert_array_equal(before[method][lead], after[method][lead])
        with self.assertRaises(PermissionError):
            list(evaluate_event('2022-06-21', [], [1]*29, score))

    def test_metric_scalar_oracle_and_regions(self):
        y = np.full(SHAPE, np.nan)
        y[0,0,:3] = [1,2,2]
        y[0,17,0] = 4
        a, b = y.copy(), y.copy()
        a[0,0,:3] = [2,4,-1]
        a[0,17,0] = 2
        b[0,0,1] = np.nan
        methods = METHODS[:2]
        sample = (CUTOFF, dict.fromkeys(LEADS,y),
                  {name:dict.fromkeys(LEADS,p) for name,p in zip(methods,(a,b))}, {})
        rows = list(evaluate_event(EVENT,[sample],np.ones(29)*2,score,methods))
        match = {(r['region'],r['mask']):r for r in rows if r['method']==methods[0] and r['lead']==1}
        for mask, errors, ratios in [('own',[1,2,-2],[1,1,-.5]), ('common',[1,-2],[1,-.5])]:
            actual=match['global',mask]
            w = [math.cos(math.radians(float(LAT[0])))]*(len(errors)-1)+[math.cos(math.radians(float(LAT[17])))]
            mean=lambda values: math.fsum(v*q for v,q in zip(values,w))/sum(w)
            self.assertEqual(actual['coverage'],len(errors)/4)
            self.assertAlmostEqual(actual['rmse'],math.sqrt(mean([e*e for e in errors])))
            self.assertAlmostEqual(actual['relative_rmse'],math.sqrt(mean([e*e for e in ratios])))
            self.assertAlmostEqual(actual['mae'],mean(list(map(abs,errors))))
            self.assertAlmostEqual(actual['bias'],mean(errors))
            self.assertAlmostEqual(actual['log_rmse'],math.sqrt(mean([math.log1p(e)**2 for e in ratios])))
        self.assertEqual(match['south_polar','own']['target_count'],3)
        self.assertEqual(match['north_polar','own']['target_count'],0)
        self.assertEqual(match['low_density','own']['target_count'],3)
        self.assertEqual(match['ilev_00','own']['target_count'],4)
        self.assertEqual(match['ilev_01','own']['target_count'],0)

    def test_event_macro_and_native_self_target_exclusion(self):
        row = dict(lead=1,region='global',method='Persistence',mask='common')
        actual, = macro_log_rmse([row|dict(event='a',log_rmse=.1,valid_count=1),
                                  row|dict(event='b',log_rmse=.3,valid_count=1000)])
        self.assertAlmostEqual(actual['macro_log_rmse'],.2)
        with self.assertRaises(ValueError):
            predict(fixture(lambda _: 1)[0], ('Native_TIE_GCM',))

    def test_external_datum_fails_before_native_io(self):
        from atmosphere.tiegcm_density_provider import TiegcmDensityProvider
        provider = TiegcmDensityProvider.__new__(TiegcmDensityProvider)
        provider.source, provider.closed, provider.manifests = 'synthetic', False, {}
        with patch.object(provider, '_column', side_effect=AssertionError('Unexpected DEN read')) as column:
            for datum in ('WGS84','GRS80','ITRS'):
                self.assertEqual(provider.query_external(datum).reason,'EXTERNAL_DATUM_UNVERIFIED')
                self.assertEqual(provider.query_native(None, None, None, None, datum=datum).reason,
                                 'DATUM_UNVERIFIED')
                with self.assertRaisesRegex(ValueError,'EXTERNAL_DATUM_UNVERIFIED'):
                    provider.density_kg_m3(datum)
            column.assert_not_called()
