"""Single-record native ZG queries, separate from the evolving-field interface."""
import numpy as np
from astropy.time import Time
from netCDF4 import Dataset, num2date

from .coverage import stencil_coverage
from .tiegcm_density_provider import DATUM, DensityResult, ROOT, TiegcmDensityProvider


class FrozenTiegcmSnapshot(TiegcmDensityProvider):
    """Read only one authorized NetCDF record; apply the native spatial stencil."""

    def __init__(self, path, record, utc):
        path = path.resolve()
        path.relative_to(ROOT)
        self.epoch = Time(utc, scale='utc')
        self.source = path.name
        self.record = record
        self.closed = False
        # Parent close() clears the cache. There is no retained NetCDF handle.
        self.cache = {}
        with Dataset(path) as data:
            actual = num2date(data['time'][record], data['time'].units,
                              only_use_cftime_datetimes=False, only_use_python_datetimes=True)
            if abs((Time(actual)-self.epoch).sec) > 1e-6:
                raise ValueError('Unexpected snapshot time')
            self.lat, self.lon = (np.asarray(data[name][:], dtype=float) for name in ('lat','lon'))
            for name, unit, scale in [('ZG','cm',.01), ('DEN','g/cm3',1000.)]:
                variable = data[name]
                if variable.dimensions != ('time','ilev','lat','lon') or variable.units != unit:
                    raise ValueError(f'Unexpected {name} schema')
                raw = np.ma.asarray(variable[record,:,:,:], dtype=float).filled(np.nan)
                raw[~np.isfinite(raw) | (abs(raw) > 1e30)] = np.nan
                self.cache[name] = raw*scale
                self.cache[name].flags.writeable = False
        if (min(len(self.lat),len(self.lon)) < 2 or not np.all(np.diff(self.lat)>0)
                or not np.all(np.diff(self.lon)>0)
                or not np.allclose(np.diff(np.r_[self.lon,self.lon[0]+360]),np.diff(self.lon)[0])):
            raise ValueError('Invalid snapshot grid')

    def query_native(self, utc, latitude_deg, longitude_deg, height_m, *, datum, vertical='log'):
        if self.closed:
            raise RuntimeError('Snapshot closed')
        if datum != DATUM:
            return DensityResult(False, reason='DATUM_UNVERIFIED')
        if vertical != 'log':
            raise ValueError('Frozen snapshot requires log-vertical interpolation')
        lat, lon, h = map(float, (latitude_deg,longitude_deg,height_m))
        if not np.isfinite([lat,lon,h]).all():
            return DensityResult(False, reason='NONFINITE_QUERY')
        if not self.lat[0] <= lat <= self.lat[-1]:
            return DensityResult(False, reason='POLAR_CAP_UNSUPPORTED')
        j = int(np.clip(np.searchsorted(self.lat,lat,side='right')-1,0,len(self.lat)-2))
        lon = (lon-self.lon[0])%360+self.lon[0]
        i = int(np.searchsorted(self.lon,lon,side='right')-1)
        k = (i+1)%len(self.lon)
        right = self.lon[k]+(360 if k==0 else 0)
        wy = (lat-self.lat[j])/(self.lat[j+1]-self.lat[j])
        wx = (lon-self.lon[i])/(right-self.lon[i])
        corners = [(y,x) for y in (j,j+1) for x in (i,k)]
        z, density = (np.array([self.cache[name][:,y,x] for y,x in corners]) for name in ('ZG','DEN'))
        gate = stencil_coverage([h],z[None],density[None],[True])
        meta = dict(snapshot=self.epoch.utc.isot,file=self.source,record=self.record,
                    corners=corners,weights=[float(wy),float(wx)])
        if gate['bad_columns']:
            return DensityResult(False,reason='INVALID_COLUMN',metadata=meta)
        meta['top_margin_m'] = float(np.min(z[:,-1]-h))
        if not gate['valid'][0]:
            return DensityResult(False,reason='VERTICAL_OUTSIDE',metadata=meta)
        brackets = [int(np.clip(np.searchsorted(zz,h,side='right')-1,0,len(zz)-2)) for zz in z]
        meta['vertical_brackets'] = [[n,float(zz[n]),float(zz[n+1])] for n,zz in zip(brackets,z)]
        values = [np.exp(np.interp(h,zz,np.log(rr))) for zz,rr in zip(z,density)]
        weights = np.outer([1-wy,wy],[1-wx,wx]).ravel()
        return DensityResult(True,float(np.dot(weights,values)),metadata=meta)


def trend_density(recent, previous, elapsed):
    """Unclipped log-linear extrapolation of collocated positive densities."""
    if min(recent,previous) <= 0 or not np.isfinite([recent,previous,elapsed]).all() or elapsed < 0:
        raise ValueError('INVALID_TREND_INPUT')
    with np.errstate(over='ignore',under='ignore'):
        rho = float(recent*np.exp((np.log(recent)-np.log(previous))*elapsed/600))
    if not np.isfinite(rho) or rho <= 0:
        raise ValueError('INVALID_TREND_OUTPUT')
    return rho
