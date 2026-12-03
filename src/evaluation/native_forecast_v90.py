"""Native-grid synthetic forecast harness for the frozen V83 contract.

No file loader is provided. Formal dates retain their existing data roles.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np

SHAPE = (29, 36, 72)
LEADS = (1, 3, 6)
METHODS = ('Persistence', 'TwoFrameLinear', 'LogLinear', 'LocalTimePersistence',
           'DailyPersistence', 'LT-AlignedDampedTrend')
LAT = np.arange(-87.5, 90, 5)
SYNTHETIC = 'SYNTHETIC_ENGINEERING_TEST'


@dataclass(frozen=True)
class History:
    cutoff: datetime
    event: str
    role: str
    allowed: frozenset
    load: object

    def __post_init__(self):
        if self.cutoff.utcoffset() != timedelta(0):
            raise ValueError("Cutoff must be timezone-aware UTC")
        if not self.event.startswith("synthetic:"):
            raise PermissionError("V90 requires a synthetic event identity")

    def read(self, offset):
        if self.role != SYNTHETIC or offset >= 0 or offset not in self.allowed:
            raise PermissionError('History role, time or whitelist rejected before load')
        return density(*self.load(self.event, self.cutoff + timedelta(hours=offset)))


def density(values, unit):
    if unit not in ('kg/m3', 'g/cm3'):
        raise ValueError('Unsupported density unit')
    field = np.asarray(values, dtype=np.float64)
    if field.shape != SHAPE:
        raise ValueError('Expected native (ilev, lat, lon) shape')
    with np.errstate(over='ignore'):
        converted = field * (1000 if unit == 'g/cm3' else 1)
    return np.where(valid(converted), converted, np.nan)


def valid(field):
    return np.isfinite(field) & (field > 0)


def predict(history, methods=METHODS):
    """Return ordered method/lead fields. Missing authorized daily frames are invalid."""
    if not methods or len(set(methods)) != len(methods) or set(methods) - set(METHODS):
        raise ValueError('Unknown or duplicate forecast method')
    offsets = (-3, -2, -1)
    if history.role != SYNTHETIC or any(h not in history.allowed for h in offsets):
        raise PermissionError('Core history is not authorized')
    if 'DailyPersistence' in methods and any(h - 24 not in history.allowed for h in LEADS):
        raise PermissionError('DailyPersistence history is not authorized')
    _, earlier, recent = (history.read(h) for h in offsets)
    output = {method: {} for method in methods}
    missing = {}
    with np.errstate(divide='ignore', invalid='ignore', over='ignore', under='ignore'):
        log_recent, log_earlier = np.log(recent), np.log(earlier)
        # V69 baseline_worker_v69.c, east source in the previous frame is +3.
        lt_change = log_recent - np.roll(log_earlier, -3, axis=-1)
        for lead in LEADS:
            elapsed = lead + 1
            shift = -3 * elapsed
            for method in methods:
                if method == 'Persistence':
                    field = recent
                elif method == 'TwoFrameLinear':
                    field = recent + elapsed * (recent - earlier)
                elif method == 'LogLinear':
                    field = np.exp(log_recent + elapsed * (log_recent - log_earlier))
                elif method == 'LocalTimePersistence':
                    field = np.roll(recent, shift, axis=-1)
                elif method == 'LT-AlignedDampedTrend':
                    beta = -3 * np.expm1(-elapsed / 3)
                    field = np.exp(np.roll(log_recent + beta * lt_change, shift, axis=-1))
                else:
                    try:
                        field = history.read(lead - 24)
                    except KeyError:
                        field = np.full(SHAPE, np.nan)
                        missing[method, lead] = 'AUTHORIZED_DAILY_FRAME_MISSING'
                output[method][lead] = field
    return output, missing


def evaluate_event(event, samples, p5, score, methods=METHODS):
    """Score same-event cutoff packets with the existing frozen V64/V67 kernel."""
    if not event.startswith("synthetic:"):
        raise PermissionError("V90 cannot score a real event")
    if not samples or not methods or len(set(methods)) != len(methods) or set(methods) - set(METHODS):
        raise ValueError('Require a nonempty paired set of frozen forecast methods')
    if len({cutoff for cutoff, *_ in samples}) != len(samples):
        raise ValueError('Duplicate cutoff identity')
    p5 = np.asarray(p5, dtype=float)
    if p5.shape != (29,) or not valid(p5).all():
        raise ValueError('Require the 29 frozen P5 thresholds')
    lat = LAT[None, None, :, None]
    weight = np.cos(np.deg2rad(lat))
    for lead in LEADS:
        target = np.stack([density(y[lead], 'kg/m3') for _, y, *_ in samples])
        forecasts = {name: np.stack([p[name][lead] for _, _, p, _ in samples]) for name in methods}
        if target.shape != (len(samples), *SHAPE) or any(p.shape != target.shape for p in forecasts.values()):
            raise ValueError('Unpaired grid')
        common = np.logical_and.reduce([valid(p) for p in forecasts.values()])
        domains = {'global': True, 'south_polar': lat <= -60, 'north_polar': lat >= 60,
                   'low_density': target <= p5[None, :, None, None]}
        domains.update({f'ilev_{i:02}': np.arange(29)[None, :, None, None] == i for i in range(29)})
        for domain, region in domains.items():
            for name, p in forecasts.items():
                for mask, shared in [('own', None), ('common', common)]:
                    result = score(target, p, weight, region, shared)
                    size = int(np.count_nonzero(np.broadcast_to(region, target.shape)))
                    yield dict(event=event, lead=lead, region=domain, method=name, mask=mask,
                               data_role=SYNTHETIC, target_identity='SYNTHETIC_NATIVE_GRID',
                               candidate_set='|'.join(methods), total_count=size,
                               invalid_count=size-result['valid_count'],
                               invalid_target_count=size-result['target_count'],
                               excluded_by_pair_count=result['target_count']-result['valid_count']
                               -result['nonfinite_count']-result['nonpositive_count'],
                               missing_history_count=sum((name, lead) in miss for _, _, _, miss in samples),
                               **result)


def macro_log_rmse(rows):
    """Average each event once per lead, region, method and mask."""
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in ('lead', 'region', 'method', 'mask'))
        values = groups.setdefault(key, {})
        if row['event'] in values:
            raise ValueError('Duplicate event in macro aggregation')
        values[row['event']] = row['log_rmse']
    for key, values in groups.items():
        finite = [v for v in values.values() if v is not None]
        yield dict(zip(('lead', 'region', 'method', 'mask'), key)) | dict(
            event_count=len(values), valid_events=len(finite),
            macro_log_rmse=float(np.mean(finite)) if finite else None)
