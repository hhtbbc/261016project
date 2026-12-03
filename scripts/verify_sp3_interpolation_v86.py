"""Offline leave-out tests on the pinned COM ephemerides, without density inputs."""
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from evaluation.sp3_reader import read_sp3
from orbit.frames import configure_time_data, gps_calendar_to_time

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'experiments/thermosphere_slr_zg_reference_v86'


def polynomial(times, position, target):
    scale = 10.0
    design = np.vander((times - target) / scale, increasing=True)
    coeff = np.linalg.solve(design, position)
    return coeff[0], coeff[1] / scale


def reconstruct(left, right, target, retained, times, position, velocity):
    bounds = [left, right]
    w = (times[target] - times[left]) / (times[right] - times[left])
    spline = CubicHermiteSpline(times[bounds], position[bounds], velocity[bounds])
    result = {
        'linear_P_and_V': ((1-w)*position[left]+w*position[right], (1-w)*velocity[left]+w*velocity[right]),
        'hermite_PV_cubic': (spline(times[target]), spline(times[target], 1)),
    }
    split = np.searchsorted(retained, target)
    for count in (4, 6):
        start = np.clip(split-count//2, 0, len(retained)-count)
        support = retained[start:start+count]
        result[f'position_polynomial_{count-1}'] = polynomial(
            times[support], position[support], times[target])
    return result


def validate(orbit, width):
    pos, vel = orbit.positions_m, orbit.velocities_m_s
    index = np.arange(len(pos))
    times = index * orbit.interval_s
    groups = {}
    # Independent holes, with valid bracketing indices at both ends.
    for first in range(1, len(index)-width, width):
        held = index[first:first+width]
        retained = np.concatenate((index[:first], index[first+width:]))
        for offset, target in enumerate(held, 1):
            values = reconstruct(first-1, first+width, target, retained, times, pos, vel)
            region = 'edge_60s' if min(target, len(index)-1-target) <= 6 else 'interior'
            for method, (p, v) in values.items():
                err = (np.linalg.norm(p-pos[target]), np.linalg.norm(v-vel[target]))
                for subset in (region, 'all'):
                    groups.setdefault((subset, method, offset), []).append(err)
    for (region, method, offset), values in groups.items():
        a = np.asarray(values)
        rows = dict(gap_s=(width+1)*10, fraction=f'{offset}/{width+1}', method=method, region=region, N=len(a))
        for col, label in enumerate(('position_m', 'velocity_m_s')):
            e = a[:, col]
            rows.update({label+'_RMS': np.sqrt(np.mean(e**2)), label+'_P95': np.percentile(e, 95),
                         label+'_max': np.max(e)})
        yield rows


def main():
    configure_time_data()
    rows = []
    pins = ROOT/'experiments/thermosphere_swarm_reference_quality_v85/sp3com_0201_header_audit.csv'
    with pins.open() as stream:
        for pin in csv.DictReader(stream):
            day = pin['day']
            raw = ROOT/'data/raw/swarm_a_reference_v85/extracted'
            path, = raw.glob(f'*SP3ACOM*{day}T235942_0201/*.sp3')
            assert sha256(path.read_bytes()).hexdigest() == pin['SHA256']
            orbit = read_sp3(path)
            assert orbit.interval_s == 10 and orbit.frame == 'IGb14' and orbit.time_system == 'GPS'
            assert all(not row['maneuver'].strip() and not row['prediction'].strip() for row in
                       ({k: v or ' ' for k, v in flag.items()} for flag in orbit.orbit_flags))
            utc = gps_calendar_to_time(orbit.epochs).utc.to_datetime().astype('datetime64[s]')
            midnight = utc[2].astype('datetime64[D]')
            target_grid = midnight + np.arange(2880)*np.timedelta64(30,'s')
            right = np.searchsorted(utc, target_grid)
            assert 0 < right[0] and right[-1] < len(utc)
            assert np.all((target_grid - utc[right-1]) == np.timedelta64(8, 's'))
            for width in (1, 2):
                rows.extend(dict(day=day, **row) for row in validate(orbit, width))
    with (DIR/'interpolation_holdout_validation.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
