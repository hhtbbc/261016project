"""Recompute frozen origin residuals without altering states or scoring new predictions."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import astropy.units as u
from astropy.time import Time, TimeDelta
from astropy.utils import iers
import erfa
import numpy as np

from run_swarm_initial_state_diagnosis_v117 import (
    DAYS, OFFSETS, V116, compare_teme, core, independent_tle_epoch,
    state_elements, teme_and_gcrs, v112,
)


def decompose(model, reference):
    radial = reference[:3] / np.linalg.norm(reference[:3])
    normal = np.cross(reference[:3], reference[3:])
    normal /= np.linalg.norm(normal)
    basis = np.array([radial, np.cross(normal, radial), normal])
    delta = model - reference
    rac = basis @ delta[:3]
    velocity_rac = basis @ delta[3:]
    phase = np.arctan2(rac[1], np.linalg.norm(reference[:3]) + rac[0])
    return dict(position_xyz_m=delta[:3].tolist(), velocity_xyz_m_s=delta[3:].tolist(),
                position_RAC_m=rac.tolist(), velocity_RAC_m_s=velocity_rac.tolist(),
                position_norm_m=float(np.linalg.norm(delta[:3])),
                velocity_norm_m_s=float(np.linalg.norm(delta[3:])),
                squared_position_share_along=float(rac[1]**2 / (rac @ rac)) if np.any(rac) else 0.,
                projected_phase_rad=float(phase),
                radius_difference_m=float(np.linalg.norm(model[:3]) - np.linalg.norm(reference[:3])),
                speed_difference_m_s=float(np.linalg.norm(model[3:]) - np.linalg.norm(reference[3:])))


def diagnose():
    _, time_receipt = core.configure_time_data()
    output = {}
    for day in DAYS:
        cfg_path = V116/day/'config.json'
        cfg = core.read_json(cfg_path)
        origin = Time(datetime.fromisoformat(cfg['window']['t0']))
        sp3 = Path(cfg['reference'])
        hdr = sp3.with_suffix('.HDR')
        tle_path = Path(f'data/raw/swarm_nonadjacent_validation_v116/{day}/selected.tle')
        sources = {str(p): core.sha(p) for p in (sp3, hdr, tle_path)}
        if any(cfg['assets'][p] != sha for p, sha in sources.items()):
            raise ValueError('Frozen input SHA mismatch')
        tle = v112.parse_tle(*tle_path.read_text().splitlines())
        if [tle.line1, tle.line2] != cfg['TLE']['lines']:
            raise ValueError('Frozen TLE identity mismatch')
        native = core.load_sp3_reference([sp3])
        anchor = native.take_exact(Time([origin]))
        p, v = core.transform_state(anchor.positions_m, anchor.velocities_m_s, anchor.times, 'ITRS', 'GCRS')
        ref = np.r_[p[0], v[0]]
        teme, model = (x[0] for x in teme_and_gcrs(tle, origin))
        if v112.digest(model) != cfg['initial_sha256']:
            raise ValueError('Frozen initial state SHA mismatch')
        transformed = compare_teme(teme[:3], teme[3:], origin)
        _, ut1_status = iers.earth_orientation_table.get().ut1_utc(origin, return_status=True)
        utc = origin.utc.datetime
        gps_offset = int(erfa.dat(utc.year, utc.month, utc.day, 0)) - 19
        gps_calendar = utc + timedelta(seconds=gps_offset)
        gps_tag = (gps_calendar.year, gps_calendar.month, gps_calendar.day,
                   gps_calendar.hour, gps_calendar.minute, gps_calendar.second)
        with sp3.open() as source:
            gps_matches = sum(tuple(map(float, line[1:].split())) == gps_tag
                              for line in source if line.startswith('*'))
        if gps_matches != 1:
            raise ValueError('Exact native GPS calendar epoch missing or repeated')
        d = decompose(model, ref)
        _, shifted = teme_and_gcrs(tle, origin + TimeDelta(OFFSETS, format='sec'))
        d.update(origin_UTC=origin.utc.isot, reference_epoch_difference_s=float((anchor.times[0]-origin).sec),
                 native_interpolation=False, GPS_minus_UTC_s=gps_offset,
                 native_GPS_calendar_label=gps_calendar.isoformat(), reference_metadata=v112.reference_grid(sp3, origin),
                 tle_epoch_UTC=tle.epoch.utc.isot,
                 independent_tle_epoch_difference_s=float((tle.epoch-independent_tle_epoch(tle.line1)).sec),
                 EOP_UT1_IERS_B=bool(ut1_status == iers.FROM_IERS_B),
                 UT1_minus_UTC_s=float(origin.delta_ut1_utc),
                 pole_arcsec=[q.to_value(u.arcsec) for q in iers.earth_orientation_table.get().pm_xy(origin)],
                 independent_TEME_chain_position_m=float(np.linalg.norm((model-transformed)[:3])),
                 independent_TEME_chain_velocity_m_s=float(np.linalg.norm((model-transformed)[3:])),
                 model_GCRS_SI=model.tolist(), reference_GCRS_SI=ref.tolist(),
                 semimajor_axis_difference_m=state_elements(model)['a_m']-state_elements(ref)['a_m'],
                 fixed_reference_offsets=[dict(offset_s=t, **decompose(x, ref)) for t, x in zip(OFFSETS, shifted)],
                 selected_TLE=cfg['TLE'], common_initial_sha256=cfg['initial_sha256'],
                 inputs_sha256={**sources, str(cfg_path.relative_to(Path.cwd())): core.sha(cfg_path)},
                 reference_point={'SP3':'CoM', 'TLE_derived':'no product-level CoM/APC bridge or offset specified',
                                  'contribution':'UNKNOWN'},
                 physical_cause='UNKNOWN')
        output[day] = d
    return dict(method='Scoring-only exact native epoch, SGP4 minus SP3COM, GCRS, RAC based on SP3COM',
                frozen_time_inputs=time_receipt, windows=output, new_scientific_propagations=0)


if __name__ == '__main__':
    print(json.dumps(diagnose(), indent=2, allow_nan=False))
