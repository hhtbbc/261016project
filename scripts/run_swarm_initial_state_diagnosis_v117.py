"""Scoring-only initial-state checks, using the original UTC origin for every residual."""
from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
from importlib.metadata import version

from astropy.time import Time, TimeDelta
from astropy.utils import iers
import astropy.units as u
import erfa
import numpy as np
from sgp4.api import Satrec, WGS72

from analyze_swarm_initial_state_comparison_v106 import initial_error
from orbit.two_body import EARTH_MU
from run_swarm_nonadjacent_validation_v116 import ROOT, EX as V116, core, safe, v112
from screen_swarm_initial_efficiency_v115 import metadata, tle_rows

TAG = 'swarm_initial_state_diagnosis_v117'
EX, RES = (ROOT/base/TAG for base in ('experiments', 'results'))
SOURCE = ROOT/'data/raw/swarm_initial_efficiency_v115/tle_candidate.json'
EXPECTED = '144f6394507a3c845fb5548f0288b7e45ea31d46ac154ee9115a4f32a8eea17f'
DAYS = ('20260707', '20260721')
OFFSETS = (-2., -1., -.5, -.1, 0., .1, .5, 1., 2.)


def compare_teme(p, v, t):
    """Manual Vallado/ERFA matrix chain and explicit time derivative of orientation."""
    def matrix(time):
        xp, yp = iers.earth_orientation_table.get().pm_xy(time)
        t1, t2 = time.tt.jd1, time.tt.jd2
        u1, u2 = time.ut1.jd1, time.ut1.jd2
        polar = erfa.pom00(xp.to_value(u.rad), yp.to_value(u.rad), 0.)
        approx_teme_to_itrs = polar @ erfa.rz(erfa.gmst82(u1, u2), np.eye(3))
        return erfa.c2t06a(t1, t2, u1, u2, xp.to_value(u.rad), yp.to_value(u.rad)).T @ approx_teme_to_itrs
    q = matrix(t)
    dt = .5
    derivative = (matrix(t+TimeDelta(dt, format='sec'))-matrix(t-TimeDelta(dt, format='sec')))/(2*dt)
    return np.r_[q@p, q@v+derivative@p]


def teme_and_gcrs(tle, t):
    dates = Time([t]) if t.isscalar else t
    p, v, _ = v112.sgp4(tle, dates)
    pg, vg = core.transform_state(p, v, dates, 'TEME', 'GCRS')
    return np.column_stack((p, v)), np.column_stack((pg, vg))


def independent_tle_epoch(line):
    yy, day_str = line[18:20], line[20:32]
    year = int(yy) + (1900 if int(yy) >= 57 else 2000)
    microseconds = int((Decimal(day_str)-1)*86400_000_000)
    return Time(datetime(year, 1, 1)+timedelta(microseconds=microseconds), scale='utc')


def state_elements(state):
    r, v = state[:3], state[3:]
    h = np.cross(r, v)
    normal = h/np.linalg.norm(h)
    node = np.cross([0., 0., 1.], normal)
    node_norm = np.linalg.norm(node)
    if node_norm < 1e-12:
        raise ValueError('Classical RAAN undefined for an equatorial orbit')
    node /= node_norm
    e_vec = np.cross(v, h)/EARTH_MU-r/np.linalg.norm(r)
    e = np.linalg.norm(e_vec)
    if e < 1e-12:
        raise ValueError('Classical argument of perigee undefined for a circular orbit')
    peri = e_vec/e
    unit_r = r/np.linalg.norm(r)
    energy = v@v/2-EARTH_MU/np.linalg.norm(r)
    a = -EARTH_MU/(2*energy)
    inclination = np.arccos(normal[2])
    raan = np.arctan2(node[1], node[0])
    argp = np.arctan2(np.cross(node, peri)@normal, node@peri)
    nu = np.arctan2(np.cross(peri, unit_r)@normal, peri@unit_r)
    eccentric = np.arctan2(np.sqrt(1-e*e)*np.sin(nu), e+np.cos(nu))
    anomaly = eccentric-e*np.sin(eccentric)
    return dict(a_m=a, n_rev_day=np.sqrt(EARTH_MU/a**3)*86400/(2*np.pi), eccentricity=e,
                inclination_deg=np.degrees(inclination), RAAN_deg=np.degrees(raan)%360,
                argument_perigee_deg=np.degrees(argp)%360, mean_anomaly_deg=np.degrees(anomaly)%360,
                energy_m2_s2=energy)


def state_differences(a, b):
    return dict(position_m=float(np.linalg.norm(a[:3]-b[:3])), velocity_m_s=float(np.linalg.norm(a[3:]-b[3:])))


def main():
    _, timing = core.configure_time_data()
    if core.sha(SOURCE) != EXPECTED:
        raise ValueError('Original SatChecker archive missing or checksum changed')
    rows = list(tle_rows(SOURCE))
    candidates, decompositions, time_audit, frame_audit, elements, samples, sources = {}, {}, {}, {}, [], [], {}
    for day in DAYS:
        cfg_path = V116/day/'config.json'
        cfg = core.read_json(cfg_path)
        when = Time(datetime.fromisoformat(cfg['window']['t0']))
        ref = ROOT/cfg['reference']
        hdr = ref.with_suffix('.HDR')
        for path in (ref, hdr):
            if core.sha(path) != cfg['assets'][str(path.relative_to(ROOT))]:
                raise ValueError('V116 SP3 or HDR hash changed')
        info = v112.reference_grid(ref, when)
        assert info['matched_epochs'] == 361 and info['satellite'] == 'L47'
        tle = v112.parse_tle(*cfg['TLE']['lines'])
        original = ROOT/f'data/raw/swarm_nonadjacent_validation_v116/{day}/selected.tle'
        if (core.sha(original) != cfg['assets'][str(original.relative_to(ROOT))]
                or original.read_text().splitlines() != [tle.line1, tle.line2]):
            raise ValueError('Selected TLE raw lines changed')
        sources[day] = dict(config_SHA256=core.sha(cfg_path), SP3_SHA256=core.sha(ref),
                            SP3_HDR_SHA256=core.sha(hdr), selected_TLE_SHA256=core.sha(original))
        sat = Satrec.twoline2rv(tle.line1, tle.line2, WGS72)
        teme, model = (x[0] for x in teme_and_gcrs(tle, when))
        np.testing.assert_array_equal(model, cfg['GCRS_si'])
        if v112.digest(model) != cfg['initial_sha256']:
            raise ValueError('Frozen GCRS state hash changed')
        native = core.load_sp3_reference([ref])
        anchor = native.take_exact(Time([when]))
        p, v = core.transform_state(anchor.positions_m, anchor.velocities_m_s, anchor.times, 'ITRS', 'GCRS')
        truth = np.r_[p[0], v[0]]
        dec = initial_error(day, 'original TLE', model, truth)
        for name in ('position_m', 'velocity_m_s', 'R_m', 'A_m', 'C_m', 'vR_m_s', 'vA_m_s', 'vC_m_s'):
            np.testing.assert_allclose(dec[name], core.read_json(V116/day/'verification.json')['initial_state'][name])
        values = state_elements(model)
        target = state_elements(truth)
        dec['radial_velocity_from_local_phase_geometry_m_s'] = -np.linalg.norm(truth[3:])/np.linalg.norm(truth[:3])*dec['A_m']
        dec['osculating_element_differences'] = {
            k: (values[k]-target[k]+180)%360-180 if k.endswith('_deg') else values[k]-target[k]
            for k in values}
        decompositions[day] = dec
        for which, e in (('original_TLE_state', values), ('SP3_at_t0', target)):
            elements.append(dict(day=day, category='osculating GCRS', record=which, epoch_UTC=when.utc.isot,
                                 **e, B_star=None, TLE_SHA256=None))

        tested = []
        for row in metadata(rows, when):
            # All candidates from the existing three-day lookback. A late
            # archive makes a record scoring-only, even if its epoch precedes t0.
            rec = v112.parse_tle(*row['lines'])
            is_selected = row['lines'] == cfg['TLE']['lines'] and row['archive_collection'] == cfg['TLE']['archive_collection']
            _, x = teme_and_gcrs(rec, when)
            delta = initial_error(day, 'candidate', x[0], truth)
            role = 'ORIGINAL' if is_selected else (
                'PRE_ORIGIN_ARCHIVE_SENSITIVITY' if row['archive_precedes_origin'] else 'POST_ORIGIN_DIAGNOSTIC_ONLY')
            digest = hashlib.sha256(('\n'.join(row['lines'])+'\n').encode('ascii')).hexdigest()
            tested.append(dict(**row, row_SHA256=digest, role=role, residual=delta))
            if day != '20260721' and not is_selected:
                continue
            ti = Satrec.twoline2rv(*row['lines'], WGS72)
            elements.append(dict(day=day, category='TLE mean TEME', record=role, epoch_UTC=rec.epoch.isot,
                                 a_m=None, n_rev_day=ti.no_kozai*1440/(2*np.pi), eccentricity=ti.ecco,
                                 inclination_deg=np.degrees(ti.inclo), RAAN_deg=np.degrees(ti.nodeo),
                                 argument_perigee_deg=np.degrees(ti.argpo), mean_anomaly_deg=np.degrees(ti.mo),
                                 energy_m2_s2=None, B_star=ti.bstar, TLE_SHA256=digest))
        if sum(row['role']=='ORIGINAL' for row in tested) != 1:
            raise ValueError('Frozen TLE does not have one exact source archive row')
        candidates[day] = tested

        utc = when.utc.datetime
        leap = int(erfa.dat(utc.year, utc.month, utc.day, 0))-19  # TAI-GPS = 19 s.
        gps_calendar = utc+timedelta(seconds=leap)
        expected_gps = (gps_calendar.year, gps_calendar.month, gps_calendar.day,
                        gps_calendar.hour, gps_calendar.minute, gps_calendar.second)
        with ref.open() as stream:
            count = sum(tuple(map(float, line[1:].split())) == expected_gps for line in stream if line.startswith('*'))
        if leap != 18 or count != 1 or abs((anchor.times[0]-when).sec) > 1e-7:
            raise ValueError('Independent GPS header alignment failed')
        independent_epoch = independent_tle_epoch(tle.line1)
        since = ((when.utc.jd1-sat.jdsatepoch)+(when.utc.jd2-sat.jdsatepochF))*1440.
        err, tis_r, tis_v = sat.sgp4_tsince(since)
        if err:
            raise ValueError('SGP4 tsince failed')
        native_epoch = Time(sat.jdsatepoch, sat.jdsatepochF, format='jd', scale='utc')
        shifted = when+TimeDelta(OFFSETS, format='sec')
        _, path = teme_and_gcrs(tle, shifted)
        time_audit[day] = dict(gps_UTC_s=leap, GPS_label_at_origin=gps_calendar.isoformat(),
            independent_tle_epoch_UTC=independent_epoch.utc.isot,
            independent_tle_epoch_error_s=float((tle.epoch-independent_epoch).sec),
            Satrec_epoch_error_s=float((tle.epoch-native_epoch).sec),
            tsince_minutes=since, sgp4_tsince_vs_split_UTC_JD=state_differences(teme, 1000*np.r_[tis_r, tis_v]),
            offsets_with_fixed_reference=[dict(offset_s=s, **initial_error(day, 'fixed t0 reference', x, truth))
                                          for s, x in zip(OFFSETS, path)],
            offset_role='Diagnostic only. Reference and official origin remain fixed.')
        back_p, back_v = core.transform_state(model[None,:3], model[None,3:], Time([when]), 'GCRS', 'TEME')
        frame_audit[day] = dict(chain='TEME→GCRS Astropy versus explicit ERFA GMST82/polar motion/c2t06a plus matrix derivative',
                              direct=state_differences(model, compare_teme(teme[:3], teme[3:], when)),
                              round_trip=state_differences(teme, np.r_[back_p[0], back_v[0]]),
                              shared_standards='Same frozen IERS-B and ERFA standards; independent matrix assembly, not independent EOP.')

        # Separated sample points for diagnostic context, not an extra RK45 propagation.
        times = when+TimeDelta(np.arange(-21600, 1, 600), format='sec')
        history = native.take_exact(times)
        hg, hv = core.transform_state(history.positions_m, history.velocities_m_s, history.times, 'ITRS', 'GCRS')
        _, predicted = teme_and_gcrs(tle, times)
        for t, estimate, ref_state in zip(times, predicted, np.column_stack((hg, hv))):
            residual = initial_error(day, 'original TLE', estimate, ref_state)
            samples.append(dict(utc=t.utc.isot, **residual, SP3_a_m=state_elements(ref_state)['a_m'],
                                TLE_state_a_m=state_elements(estimate)['a_m']))

    for summary in (time_audit, frame_audit):
        for row in summary.values():
            value = row.get('direct', row.get('sgp4_tsince_vs_split_UTC_JD'))
            if value['position_m'] > .01 or value['velocity_m_s'] > .001:
                raise ValueError('Independent time or coordinate check did not agree')
    core.dump(safe(EX/'tle_candidate_audit.json'), dict(archive_SHA256=EXPECTED,
        source_archive_record_count=len(rows), three_day_candidates=candidates,
        no_official_publication_or_reselection=True, library=f'sgp4 {version("sgp4")} WGS72'))
    core.dump(safe(EX/'initial_residual_decomposition.json'), decompositions)
    core.dump(safe(EX/'time_scale_audit.json'), time_audit)
    core.dump(safe(EX/'frame_conversion_audit.json'), frame_audit)
    core.table(safe(EX/'orbital_elements_comparison.csv'), elements)
    core.table(safe(RES/'pre_origin_residual_samples.csv'), samples)
    core.dump(safe(EX/'diagnosis_receipt.json'), dict(
        classification='Scoring-only historical diagnosis, no state adjustment or new six-hour science',
        raw_TLE_archive_SHA256=EXPECTED, config_assets=sources,
        time_data={k:timing[k]['sha256'] for k in ('iers_b','leap_seconds')},
        inputs_same_as_V116=True, diagnostic_continuation_seconds=0,
        tools={k:version(k) for k in ('sgp4','astropy','pyerfa','numpy')}))


if __name__ == '__main__':
    main()
