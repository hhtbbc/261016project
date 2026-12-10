"""Conditional Swarm along-track forecast, using only pre-cutoff density."""
from dataclasses import dataclass

import numpy as np

METHODS = ('Persistence', 'TwoFrameLinear', 'LogLinear')
# Engineering spatial support, not atmospheric decorrelation scales.
LIMITS = np.array([5., 30., 15000., 1.])  # deg lat/lon, m, h


def cyclic_difference(a, b, cycle):
    return (a - b + cycle / 2) % cycle - cycle / 2


def extrapolate(previous, recent, elapsed, separation):
    """V83 formula family adapted to actual elapsed and match interval."""
    if not np.isfinite(recent) or recent <= 0:
        return np.full(3, np.nan)
    if not np.isfinite(previous) or previous <= 0:
        return np.array([recent, np.nan, np.nan])
    if not np.isfinite(separation) or separation <= 0 or elapsed < 0:
        raise ValueError('Invalid signed forecast or historical interval')
    steps = elapsed / separation
    with np.errstate(over='ignore', under='ignore', invalid='ignore'):
        values = np.array([recent, recent + steps * (recent - previous),
                           np.exp(np.log(recent) + steps * (np.log(recent) - np.log(previous)))])
    return np.where(np.isfinite(values) & (values > 0), values, np.nan)


@dataclass
class PhaseForecast:
    seconds: np.ndarray
    density: np.ndarray
    coordinates: np.ndarray
    flags: np.ndarray
    indices: np.ndarray
    period: float

    def __post_init__(self):
        if (len(self.seconds) < 2 or not np.isfinite(self.seconds).all()
                or not np.all(np.diff(self.seconds) == 30)
                or self.seconds[0] < -10800 or self.seconds[-1] >= 0
                or not np.isfinite(self.period) or self.period <= 30):
            raise ValueError('History must be consecutive pre-cutoff 30-second samples')
        n = len(self.seconds)
        if (self.density.shape != (n,) or self.coordinates.shape != (n, 4)
                or self.flags.shape != (n,) or self.indices.shape != (n,)):
            raise ValueError('Malformed historical sample arrays')

    def match(self, phase_time, coordinates):
        idx = int(np.searchsorted(self.seconds, phase_time))
        if idx < len(self.seconds) and self.seconds[idx] == phase_time:
            support = np.array([idx])
        elif 0 < idx < len(self.seconds):
            support = np.array([idx - 1, idx])
        else:
            return np.nan, {'reason': 'OUTSIDE_HISTORY'}
        displacement = np.abs(self.coordinates[support] - coordinates)
        for column, cycle in ((1, 360), (3, 24)):
            displacement[:, column] = np.abs(cyclic_difference(
                self.coordinates[support, column], coordinates[column], cycle))
        distances = np.max(displacement, axis=0)
        audit = dict(indices=self.indices[support].tolist(), flags=self.flags[support].tolist(),
                     query_history_seconds=phase_time, distance=distances.tolist())
        if (np.any(self.flags[support] != 0) or not np.isfinite(self.density[support]).all()
                or np.any((self.density[support] <= 0) | (self.density[support] >= 9e32))):
            return np.nan, dict(audit, reason='INVALID_SOURCE')
        if not np.isfinite(distances).all() or np.any(distances > LIMITS):
            return np.nan, dict(audit, reason='SPATIAL_SUPPORT')
        return float(np.interp(phase_time, self.seconds[support], self.density[support])), dict(audit, reason='OK')

    def query(self, seconds, coordinates):
        """Accept any forecast instant and position with valid bracketing support."""
        if not 0 <= seconds <= 21600:
            raise ValueError('Outside forecast time interval')
        recent_time = seconds % self.period - self.period
        recent, audit_recent = self.match(recent_time, coordinates)
        previous, audit_previous = self.match(recent_time - self.period, coordinates)
        return extrapolate(previous, recent, seconds - recent_time, self.period), {
            'recent': audit_recent, 'previous': audit_previous,
            'dt_pred_s': seconds - recent_time, 'dt_hist_s': self.period}
