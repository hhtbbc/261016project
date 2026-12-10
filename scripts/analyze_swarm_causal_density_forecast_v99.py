"""Evaluate sealed V99 predictions and report the coupling admission gate."""
from collections import Counter
import csv
import json
import math

import cdflib
import numpy as np

from run_swarm_causal_density_forecast_v99 import DATES, EX, RES, ROOT, T0, TARGET, read_window, v98
from atmosphere.swarm_causal_density_forecast import METHODS


def score(observed, forecast, mask):
    if not mask.any():
        return dict(MAE=None, RMSE=None, Bias=None, Relative_RMS=None, Log_RMSE=None)
    y, p = observed[mask], forecast[mask]
    error = p - y
    relative = error / y
    log_error = np.log(p) - np.log(y)
    return dict(MAE=float(np.mean(abs(error))), RMSE=float(np.sqrt(np.mean(error**2))),
                Bias=float(error.mean()), Relative_RMS=float(np.sqrt(np.mean(relative**2))),
                Log_RMSE=float(np.sqrt(np.mean(log_error**2))))


def read_frozen(date):
    freeze = v98.prior.read_json(EX / f'{date}_freeze.json')
    path = RES / f'{date}_frozen_predictions.csv'
    v98.v96.verify(path, freeze['prediction_SHA256'])
    with path.open(newline='') as file:
        rows = list(csv.DictReader(file))
    np.testing.assert_array_equal([int(row['seconds']) for row in rows], TARGET)
    # Prove the logged indices and byte intervals never include a target row.
    first, stop = freeze['history_index_bounds']
    if stop != (T0+29)//30:
        raise ValueError('Historical and evaluation windows must be disjoint')
    for interval in freeze['historical_density_byte_reads']:
        if not first <= interval['first_record'] < interval['exclusive_end_record'] <= stop:
            raise ValueError('Past density receipt outside history')
    for row in rows:
        audit = json.loads(row['match'])
        for match in ('previous', 'recent'):
            if any(not first <= i < stop for i in audit[match].get('indices', [])):
                raise ValueError('Forbidden source index')
    return freeze, rows


def evaluate():
    # Verify both date packets before opening the first future density variable.
    frozen = {date: read_frozen(date) for date in DATES}
    metrics, coverage, series, diagnostics = [], [], [], {}
    for date, (receipt, rows) in frozen.items():
        path = ROOT / receipt['CDF']
        v98.v96.verify(path, receipt['expected_CDF_SHA256'])
        start, stop = (T0+29)//30, (T0+21600)//30+1
        with cdflib.CDF(path) as cdf:
            observed, reads = read_window(cdf, path, date, start, stop)
            flags = cdf.varget('validity_flag', startrec=start, endrec=stop-1)
        label_ok = (flags == 0) & np.isfinite(observed) & (observed > 0) & (observed < 9e32)
        forecasts = np.array([[float(row[m]) for m in METHODS] for row in rows[1:-1]])
        support = np.isfinite(forecasts) & (forecasts > 0)
        common = support.all(axis=1)
        for hours in (1, 3, 6):
            window = (TARGET[1:-1] <= hours*3600)
            denominator = np.count_nonzero(window & label_ok)
            for idx, method in enumerate(METHODS):
                for name, condition in [('own', support[:, idx]), ('common', common)]:
                    mask = window & label_ok & condition
                    result = score(observed, forecasts[:, idx], mask)
                    if mask.any():
                        pairs = zip(observed[mask], forecasts[mask, idx])
                        ref = math.sqrt(math.fsum((float(p)-float(y))**2 for y,p in pairs)/int(mask.sum()))
                        np.testing.assert_allclose(result['RMSE'], ref, rtol=1e-14, atol=0)
                    metrics.append(dict(date=date, hours=hours, method=method, mask=name,
                                        n=int(mask.sum()), valid_labels=int(denominator),
                                        coverage=int(mask.sum())/denominator if denominator else None, **result))
                coverage.append(dict(date=date, hours=hours, method=method,
                                     forecast_probes=int(window.sum()), supported=int((window & support[:,idx]).sum()),
                                     spatial_only=int(sum(
                                         json.loads(row['match'])['recent']['reason']=='OK'
                                         and (idx == 0 or json.loads(row['match'])['previous']['reason']=='OK')
                                         for row in rows[1:1+int(window.sum())]))))
        reasons = {key: dict(Counter(json.loads(row['match'])[key]['reason'] for row in rows))
                   for key in ('recent','previous')}
        diagnostics[date] = dict(eval_density_byte_reads=reads, valid_labels=int(label_ok.sum()),
                                 unique_common_full_window=int(common.sum()), match_reasons=reasons,
                                 RK45='BLOCKED_INCOMPLETE_SPATIAL_OR_POSITIVE_SUPPORT',
                                 full_probe_coverage=receipt['full_probe_coverage'],
                                 nonpositive_or_nonfinite_after_supported_match={
                                     m: sum(not np.isfinite(float(row[m])) and
                                            json.loads(row['match'])['recent']['reason']=='OK' and
                                            (i==0 or json.loads(row['match'])['previous']['reason']=='OK')
                                            for row in rows)
                                     for i,m in enumerate(METHODS)})
        for index, row in enumerate(rows[1:-1]):
            series.append(dict(date=date, seconds=int(row['seconds']),
                               observed=float(observed[index]) if label_ok[index] else None,
                               flag=int(flags[index]), common=bool(common[index] and label_ok[index]),
                               **{m: float(row[m]) for m in METHODS}))
    v98.prior.table(RES/'density_metrics.csv', metrics)
    v98.prior.table(RES/'spatial_coverage.csv', coverage)
    v98.prior.table(RES/'density_timeseries.csv', series)
    v98.prior.dump(EX/'evaluation_receipt.json', diagnostics)
    plot(series)


def plot(series):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    with (v98.RES/'orbit_error_timeseries.csv').open(newline='') as file:
        old = list(csv.DictReader(file))
    for date in DATES:
        rows = [row for row in series if row['date'] == date]
        t = np.array([row['seconds'] for row in rows])/3600
        y = np.array([row['observed'] for row in rows], dtype=float)
        fig, ax = plt.subplots(figsize=(9,3.5))
        for method in METHODS:
            p = np.array([row[method] for row in rows])
            ax.plot(t, 100*(p-y)/y, '.', ms=2, label=method)
        ax.set(xlabel='Hours from cutoff', ylabel='Relative density error (%)',
               title=f'{date} Swarm-A | Retrospective time-causal | own support')
        ax.set_yscale('symlog', linthresh=10)
        ax.legend()
        fig.tight_layout()
        with (RES/f'{date}_density_errors.png').open('xb') as handle:
            fig.savefig(handle, dpi=130)
        plt.close(fig)

        fig, axes = plt.subplots(2,2,figsize=(9,6),sharex=True)
        for method, label in [('A','SGP4'),('B','MSISE-00 hindsight'),('C','DNS replay oracle')]:
            track = [row for row in old if row['date']==date and row['method']==method]
            for ax, variable in zip(axes.flat, ('position_m','R_m','A_m','C_m')):
                ax.plot([int(row['seconds'])/3600 for row in track],
                        [float(row[variable]) for row in track], label=label)
                ax.set(xlabel='Hours from cutoff', ylabel=variable.replace('_m',' (m)'))
        axes[0,0].legend(fontsize=8)
        fig.suptitle(f'{date} | V98 references reused | No V99 orbit propagation')
        fig.tight_layout()
        with (RES/f'{date}_historical_orbit_references.png').open('xb') as handle:
            fig.savefig(handle, dpi=130)
        plt.close(fig)


if __name__ == '__main__':
    evaluate()
