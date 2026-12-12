"""Opt-in, one-state memoization of the frozen EarthFixedFrame transformation."""
from time import perf_counter

from astropy.utils import iers
import numpy as np


class SharedEarthFixedFrame:
    """Reuse one bit-identical state evaluated with the same frozen EOP object."""

    def __init__(self, frame):
        self._frame = frame
        self._entry = None
        self.total_calls = 0
        self.cache_hits = 0
        self._times = []

    def state_to_itrs(self, seconds, position, velocity):
        r, v = np.asarray(position, dtype='<f8'), np.asarray(velocity, dtype='<f8')
        state = np.r_[float(seconds), r, v]
        if r.shape != (3,) or v.shape != (3,) or not np.isfinite(state).all():
            raise ValueError('Expected finite scalar time and Cartesian position and velocity')
        epoch = self._frame.epoch
        key = (epoch.scale, epoch.jd1, epoch.jd2, state.tobytes())
        eop = iers.earth_orientation_table.get()
        self.total_calls += 1
        if self._entry is not None and self._entry[0] is eop and self._entry[1] == key:
            self.cache_hits += 1
            return self._entry[2]
        start = perf_counter()
        t, p, w, q = self._frame.state_to_itrs(seconds, r, v)
        self._times.append(perf_counter()-start)
        for array in (p, w, q):
            array.setflags(write=False)
        result = (t, p, w, q)
        self._entry = (eop, key, result)
        return result

    def stats(self):
        times = np.asarray(self._times)
        return dict(total_calls=self.total_calls, cache_hits=self.cache_hits, transform_calls=len(times),
                    transform_time_s=float(times.sum()), mean_s=float(times.mean()) if len(times) else None,
                    p95_s=float(np.percentile(times, 95)) if len(times) else None,
                    hit_rate=self.cache_hits/self.total_calls if self.total_calls else 0.)
