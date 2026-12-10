"""Provisional, retrospective along-track density; no spatial field or fallback."""
import numpy as np


class AlongTrackDensityReplay:
    labels = ('ALONG_TRACK_OBSERVATION_REPLAY','HINDCAST','PROVISIONAL')

    def __init__(self, epoch, times, density, valid, indices, log_query):
        self.epoch = epoch
        self.times = times.utc
        self.seconds = np.asarray((times-epoch).sec)
        self.density = np.array(density, dtype=float)
        self.valid = np.array(valid, dtype=bool)
        self.indices = np.array(indices, dtype=int)
        n = len(self.seconds)
        if n<2 or any(x.shape!=(n,) for x in (self.density,self.valid,self.indices)):
            raise ValueError('Aligned replay arrays required')
        if not np.isfinite(self.seconds).all() or np.any(np.diff(self.seconds)<=0) or np.any(np.diff(self.indices)<=0):
            raise ValueError('Ordered original replay records required')
        if not np.all(np.isfinite(self.density[self.valid]) & (self.density[self.valid]>0)):
            raise ValueError('Invalid density marked valid')
        self.log_query = log_query

    def sample(self, seconds):
        x = self.seconds
        if not np.isfinite(seconds) or seconds<x[0] or seconds>x[-1]:
            raise ValueError('Replay query outside observations')
        right = int(np.searchsorted(x,seconds))
        left = right if x[right]==seconds else right-1
        if not (self.valid[left] and self.valid[right]):
            raise ValueError('Replay query touches invalid observation')
        if right!=left and (self.indices[right]-self.indices[left]!=1 or abs(x[right]-x[left]-30)>1e-6):
            raise ValueError('Replay query bridges a missing observation')
        w = 0. if right==left else (seconds-x[left])/(x[right]-x[left])
        lo,hi = self.density[[left,right]]
        return dict(left_id=int(self.indices[left]),right_id=int(self.indices[right]),
            left_UTC=self.times[left].isot,right_UTC=self.times[right].isot,
            left_density=float(lo),right_density=float(hi),weight_right=float(w),
            density_kg_m3=float((1-w)*lo+w*hi))

    def validate_span(self, start, end):
        if start>=end:
            raise ValueError('Replay span must be forward')
        self.sample(start)
        self.sample(end)
        for lo,hi in zip(self.seconds[:-1],self.seconds[1:]):
            if lo<end and hi>start:
                self.sample((lo+hi)/2)

    def density_kg_m3(self, query):
        seconds = float((query.utc-self.epoch).sec)
        try:
            record = self.sample(seconds)
        except ValueError as error:
            self.log_query(dict(seconds=seconds,query_UTC=query.utc.isot,failure=str(error)))
            raise
        self.log_query(dict(seconds=seconds,query_UTC=query.utc.isot,**record))
        return record['density_kg_m3']
