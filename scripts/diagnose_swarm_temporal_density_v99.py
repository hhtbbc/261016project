"""V99 secondary literal formulas, with no admission as spatial density."""
from collections import defaultdict
import csv
import sys

import cdflib
import numpy as np

from atmosphere.swarm_causal_density_forecast import METHODS, extrapolate
from run_swarm_causal_density_forecast_v99 import DATES, EX, RES, ROOT, T0, TARGET, read_window, v98
from analyze_swarm_causal_density_forecast_v99 import score


def freeze():
    for date in DATES:
        original = v98.prior.read_json(EX/f'{date}_freeze.json')
        path = ROOT/original['CDF']
        stop = (T0+29)//30
        with cdflib.CDF(path) as cdf:
            rho, audit = read_window(cdf, path, date, stop-2, stop)
            flags = cdf.varget('validity_flag', startrec=stop-2, endrec=stop-1)
        if not np.all(flags == 0) or not np.all(np.isfinite(rho) & (rho > 0) & (rho < 9e32)):
            raise ValueError('Literal two-frame inputs are invalid')
        last = (stop-1)*30
        output = RES/f'{date}_temporal_diagnostic_frozen.csv'
        rows = [dict(seconds=int(sec), **dict(zip(METHODS, extrapolate(*rho, sec+T0-last, 30))))
                for sec in TARGET[1:-1]]
        v98.prior.table(output, rows)
        v98.prior.dump(EX/f'{date}_temporal_freeze.json', dict(
            status='EXPLORATORY_TIME_ONLY_NO_SPATIAL_ADMISSION',
            history_read=audit, history_density=rho.tolist(), dt_hist_s=30,
            last_sample_seconds_from_t0=last-T0, prediction_SHA256=v98.prior.sha(output)))


def evaluate():
    rows, errors = [], defaultdict(list)
    for date in DATES:
        original = v98.prior.read_json(EX/f'{date}_freeze.json')
        receipt = v98.prior.read_json(EX/f'{date}_temporal_freeze.json')
        path = RES/f'{date}_temporal_diagnostic_frozen.csv'
        v98.v96.verify(path, receipt['prediction_SHA256'])
        with path.open(newline='') as handle:
            pred = list(csv.DictReader(handle))
        np.testing.assert_array_equal([int(row['seconds']) for row in pred], TARGET[1:-1])
        predicted = np.array([[float(row[m]) for m in METHODS] for row in pred])
        source = ROOT/original['CDF']
        v98.v96.verify(source, original['expected_CDF_SHA256'])
        with cdflib.CDF(source) as cdf:
            first, stop = (T0+29)//30, (T0+21600)//30+1
            observed, _ = read_window(cdf, source, date, first, stop)
            flags = cdf.varget('validity_flag', startrec=first, endrec=stop-1)
        label_ok = (flags == 0) & np.isfinite(observed) & (observed > 0) & (observed < 9e32)
        valid = np.isfinite(predicted) & (predicted > 0)
        for idx, method in enumerate(METHODS):
            errors[date].append(np.where(label_ok & valid[:,idx], 100*(predicted[:,idx]-observed)/observed, np.nan))
            for hours in (1,3,6):
                inside = (TARGET[1:-1] <= hours*3600) & label_ok
                for kind, support in [('own', valid[:,idx]), ('common', valid.all(axis=1))]:
                    selected = inside & support
                    n, denominator = int(selected.sum()), int(inside.sum())
                    rows.append(dict(date=date, method=method, hours=hours, mask=kind, n=n,
                                     coverage=n/denominator if denominator else None,
                                     **score(observed, predicted[:,idx], selected)))
    v98.prior.table(RES/'temporal_only_diagnostic_metrics.csv', rows)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2,1,figsize=(9,6),sharex=True)
    for ax, date in zip(axes, DATES):
        for method, error in zip(METHODS, errors[date]):
            ax.plot(TARGET[1:-1]/3600, error, label=method)
        ax.set(yscale='symlog', ylabel='Relative error (%)', title=date)
        ax.legend()
    axes[-1].set_xlabel('Hours from cutoff')
    fig.suptitle('Literal time-only sensitivity | No spatial admission')
    fig.tight_layout()
    with (RES/'temporal_only_diagnostic_errors.png').open('xb') as handle:
        fig.savefig(handle, dpi=130)
    plt.close(fig)


if __name__ == '__main__':
    {'freeze': freeze, 'evaluate': evaluate}[sys.argv[1]]()
