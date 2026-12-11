"""EGM2008 Cartesian force with stable fully normalized recurrences."""
import ctypes
import hashlib
from math import sqrt
from pathlib import Path

import numpy as np

from orbit.spherical_harmonics_gravity import GM, RADIUS_M


def read_egm2008_prefix(path, sha256):
    """Read a verified, bounded official prefix with a complete triangle."""
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError('Gravity coefficient SHA mismatch')
    header, body = data.decode('ascii').split('end_of_head', 1)
    fields = dict(line.split() for line in header.splitlines() if len(line.split()) == 2)
    actual = (fields['modelname'], float(fields['earth_gravity_constant']), float(fields['radius']),
              fields['norm'], fields['tide_system'])
    if actual != ('EGM2008', GM, RADIUS_M, 'fully_normalized', 'tide_free'):
        raise ValueError('Unexpected gravity normalization, model or constants')
    coefficients = {}
    for line in body.splitlines():
        row = line.split()
        if not row or row[0] != 'gfc':
            continue
        n, m = map(int, row[1:3])
        if (n, m) in coefficients or not 0 <= m <= n <= 90 or n == 1 or len(row) != 7:
            raise ValueError(f'Invalid coefficient at {(n, m)}')
        coefficients[n, m] = tuple(float(value.lower().replace('d', 'e')) for value in row[3:5])
    degree = max(n for n, _ in coefficients)
    expected = {(n, m) for n in range(degree+1) if n != 1 for m in range(n+1)}
    if coefficients.keys() != expected or coefficients[0, 0] != (1., 0.):
        raise ValueError('Incomplete gravity source')
    coefficients.update({(1, 0): (0., 0.), (1, 1): (0., 0.)})
    return coefficients


class HighDegreeEarthGravity:
    """Static gravitational potential and acceleration in ITRS, including C00."""

    gm = GM
    radius_m = RADIUS_M

    def __init__(self, degree, order, coefficients, library):
        if not isinstance(degree, int) or not isinstance(order, int) or not 0 <= order <= degree <= 90:
            raise ValueError('Require integer 0 <= order <= degree <= 90')
        self.degree, self.order = degree, order
        self.coefficients = {(n, m): coefficients[n, m]
                             for n in range(degree+1) for m in range(min(n, order)+1)}
        if not np.isfinite(list(self.coefficients.values())).all():
            raise ValueError('Nonfinite gravity coefficients')
        shape = (degree+1, degree+1)
        c, s, a, b = (np.zeros(shape) for _ in range(4))
        sector = np.zeros(degree+1)
        for (n, m), (cv, sv) in self.coefficients.items():
            c[n, m], s[n, m] = cv, sv
            if n > m:
                a[n, m] = sqrt((4*n*n-1)/(n*n-m*m))
            if n > m+1:
                b[n, m] = sqrt((2*n+1)*((n-1)**2-m*m)/((2*n-3)*(n*n-m*m)))
            if n == m and m:
                sector[m] = sqrt(3) if m == 1 else sqrt((2*m+1)/(2*m))
        self._arrays = c, s, a, b, sector
        self._kernel = ctypes.CDLL(str(Path(library).resolve(strict=True))).gravity_evaluate
        vector = np.ctypeslib.ndpointer(dtype=np.float64, flags='C_CONTIGUOUS')
        self._kernel.argtypes = [ctypes.c_int, ctypes.c_int] + [vector]*7
        self._kernel.restype = None

    def evaluate_itrs(self, position_m):
        """Return mechanical potential in m²/s² and acceleration in m/s²."""
        position = np.asarray(position_m)
        if position.shape != (3,) or np.iscomplexobj(position) or not np.isfinite(position).all():
            raise ValueError('Finite Cartesian position required')
        q = np.ascontiguousarray(position / self.radius_m, dtype=np.float64)
        if not np.any(q):
            raise ValueError('Gravity is undefined at the origin')
        result = np.empty(4)
        self._kernel(self.degree, self.order, *self._arrays, q, result)
        if not np.isfinite(result).all():
            raise ValueError('Nonfinite gravity evaluation')
        return -self.gm/self.radius_m*result[0], self.gm/self.radius_m**2*result[1:]

    def acceleration_itrs(self, position_m):
        return self.evaluate_itrs(position_m)[1]

    def potential_itrs(self, position_m):
        return self.evaluate_itrs(position_m)[0]
