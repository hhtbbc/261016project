"""Freeze two V115 candidates, and run the independent frame-cache benchmark."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import time
from urllib.parse import urlencode
from urllib.request import urlopen
import traceback

from astropy.time import Time, TimeDelta
import numpy as np

import run_swarm_multiday_density_orbit_v114 as v114
import run_swarm_initial_efficiency_v115 as v115
from screen_swarm_initial_efficiency_v115 import metadata, tle_rows

core, ROOT, v112, v113 = v114.core, v114.ROOT, v114.v112, v114.v113
TAG = 'swarm_nonadjacent_validation_v116'
EX, RAW, RES = (ROOT / base / TAG for base in ('experiments', 'data/raw', 'results'))
DAYS = ('20260707', '20260721')
PERF_EX, PERF_RAW = EX/'frame_cache', RAW/'frame_cache'
TIME_MANIFEST = ROOT/'logs/20261020_frozen_time_data.json'


def safe(path):
    if path.resolve() != path or not path.is_relative_to(ROOT):
        raise ValueError('Require project-local, non-symlink path')
    return path


def choose_workspace():
    # V114 algorithms use module-level roots. Bind them only in this V116 process.
    v114.EX, v114.RAW, v114.RES, v114.DAYS = EX, RAW, RES, DAYS


def freeze():
    source = v115.EX/'candidate_windows.json'
    candidates = core.read_json(source)
    for name, sha in candidates['asset_sha256'].items():
        if core.sha(ROOT/name) != sha:
            raise ValueError(f'V115 asset changed: {name}')
    reg = {}
    for row in candidates['selected']:
        day = row['date'].replace('-', '')
        if day not in DAYS or row['t0'] != f"{row['date']}T06:00:02.000":
            raise ValueError('V115 preregistered origin changed')
        reg[day] = dict(t0=row['t0']+'+00:00', end=row['end']+'+00:00',
                        calibration_start=row['calibration_start']+'+00:00',
                        sp3=row['SP3COM'], dns=row['DNSAPOD'],
                        tle=row['TLE_pre_origin_archive_candidate'], driver={
                            k: row[k] for k in ('f107_previous_day', 'f107a_centered81', 'ap')})
    if tuple(reg) != DAYS:
        raise ValueError('Unexpected date selection')
    core.dump(safe(EX/'protocol.json'), dict(windows=reg, candidate_sha256=core.sha(source),
              inherited_assets=candidates['asset_sha256'], RK45=v112.RK45, labels=v112.LABELS,
              stages='Metadata-only reference admission, history-only density fit, then propagate and score',
              methods=['B0', 'B3', 'B4'], calibration=dict(hours=3, shrinkage=.5, minimum_count=288, minimum_span_s=6000),
              output_step_s=60, output_count=361))
    if (PERF_EX/'protocol.json').exists():
        return
    baseline = v115.WINDOW
    cfg = v114.frozen_config(baseline)
    cal = v114.calibration_for(baseline, cfg)
    old = core.read_json(v115.EX/'full_P0.json')
    if old['trajectory_SHA256'] != core.sha(baseline.raw/'full_B4.npz'):
        raise ValueError('V114 and V115 baselines disagree')
    core.dump(safe(PERF_EX/'protocol.json'), dict(short_seconds=600, full_seconds=21600, RK45=v112.RK45,
              limits=v115.LIMITS, target_pct=20, order=['P0', 'P2'], config_sha256=core.sha(baseline.ex/'config.json'),
              calibration_sha256=core.sha(baseline.ex/'calibration.json'), initial_sha256=cfg['initial_sha256'],
              historical_sha256=old['trajectory_SHA256'], multiplier=cal['multiplier'],
              logging='Identical V95 full RHS journals', python=platform.python_version(),
              host=platform.machine(), cpu=next(x.strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))))


def download(w):
    receipts = {}
    for key in ('sp3', 'dns'):
        prod = w.prereg[key]
        target = safe(w.raw/prod['name'])
        url = 'https://swarm-diss.eo.esa.int/?' + urlencode(dict(do='download', file=prod['path']))
        start = datetime.now(timezone.utc).isoformat()
        try:
            with urlopen(url, timeout=45) as response:
                payload = response.read(prod['size']+1)
                status = response.status
                headers = dict(response.headers)
            if len(payload) != prod['size'] or status != 200:
                raise ValueError('Archive size or status differs from preregistration')
            with target.open('xb') as out:
                out.write(payload)
        except Exception as exc:
            receipts[prod['name']] = dict(url=url, version=prod['name'][-8:-4], request_start_UTC=start,
                                         failed_UTC=datetime.now(timezone.utc).isoformat(), error=str(exc),
                                         http_status=getattr(exc, 'code', None))
        else:
            receipts[prod['name']] = dict(product=prod['name'], url=url, version=prod['name'][-8:-4],
                request_start_UTC=start, received_complete_UTC=datetime.now(timezone.utc).isoformat(),
                http_status=status, bytes=len(payload), sha256=core.sha(target), path=str(target.relative_to(ROOT)),
                HTTP_Date=headers.get('Date'), HTTP_Last_Modified=headers.get('Last-Modified'), formal_publication_UTC=None)
    core.dump(safe(w.ex/'download.json'), receipts)


def reference_grid(path, epoch):
    info = v112.reference_grid(path, epoch)
    with path.open(encoding='ascii') as stream:
        labels = [datetime(*map(int, row[1:].split()[:5])) +
                  v112.timedelta(seconds=float(row[1:].split()[5])) for row in stream if row.startswith('*')]
    utc = v112.gps_calendar_to_time(labels)
    cadence = (utc[1:]-utc[:-1]).sec
    if not np.allclose(cadence, 10, atol=1e-6, rtol=0):
        raise ValueError('Unexpected native reference cadence')
    return dict(info, native_count=len(labels), cadence_s=10,
                first_label_GPS=labels[0].isoformat(), last_label_GPS=labels[-1].isoformat(),
                first_UTC=utc[0].utc.isot, last_UTC=utc[-1].utc.isot,
                phase_UTC_s=round(float(utc[0].utc.datetime.second % 10), 6),
                GPS_minus_UTC_s=(labels[0]-utc[0].utc.datetime).total_seconds(),
                first_evaluation_UTC=epoch.utc.isot, last_evaluation_UTC=(epoch+TimeDelta(21600, format='sec')).utc.isot,
                read_pv_values=False)


def prepare_config(w):
    tick = time.perf_counter()
    reg = w.prereg
    proto = core.read_json(EX/'protocol.json')
    if core.sha(v115.EX/'candidate_windows.json') != proto['candidate_sha256']:
        raise ValueError('Candidate source changed')
    source = ROOT/'data/raw'/v115.TAG
    inherited = ['tle_candidate.json', 'candidate_gfz_normalized.json', 'Fobs.json', 'ap.json', 'Ap.json']
    for name in inherited:
        if core.sha(source/name) != proto['inherited_assets'][str((source/name).relative_to(ROOT))]:
            raise ValueError('Inherited TLE or GFZ source changed')
    epoch = Time(datetime.fromisoformat(reg['t0']), scale='utc')
    table, manifest = core.configure_time_data()
    eop = v112.check_eop(epoch+TimeDelta([-10800, 0, 21600, 21601], format='sec'), table)
    archive = v114.unpack(w, reg['sp3']['name'], ('.sp3', '.HDR'))
    ref = archive.with_suffix('.sp3')
    info = reference_grid(ref, epoch)
    drivers = core.FrozenGfzDrivers(source/'candidate_gfz_normalized.json')
    driver = drivers.at(epoch)
    for name, value in reg['driver'].items():
        np.testing.assert_array_equal(getattr(driver, name), value)
    tle_source = source/'tle_candidate.json'
    rows = list(tle_rows(tle_source))
    selected = next(x for x in metadata(rows, epoch) if x['archive_precedes_origin'])
    if selected != reg['tle'] or not Time(selected['archive_collection'].removesuffix(' UTC')) < epoch:
        raise ValueError('Pre-origin archived TLE does not match frozen candidate')
    tle = v112.parse_tle(*selected['lines'])
    tle_path = safe(w.raw/'selected.tle')
    with tle_path.open('x') as out:
        out.write(tle.line1+'\n'+tle.line2+'\n')
    started = time.perf_counter()
    times = Time([epoch])
    p, v, _ = v112.sgp4(tle, times)
    pg, vg = core.transform_state(p, v, times, 'TEME', 'GCRS')
    state = np.r_[pg[0], vg[0]]
    conversion = time.perf_counter()-started
    assets = [archive, ref, ref.with_suffix('.HDR'), tle_path, TIME_MANIFEST,
              *(source/name for name in inherited), core.H6,
              *(ROOT/manifest[k]['path'] for k in ('iers_b', 'leap_seconds'))]
    receipts = core.read_json(v115.EX/'candidate_source_receipts.json')
    core.dump(safe(w.ex/'reused_source_receipts.json'), dict(
        download={name: receipts[name] for name in inherited if name in receipts},
        frozen_time={k: manifest[k] for k in ('iers_b', 'leap_seconds')},
        frozen_time_origin='Pre-existing versioned astropy-iers-data package files; no HTTP download in V116'))
    core.dump(safe(w.ex/'config.json'), dict(day=w.day, window=reg, labels=v112.LABELS, RK45=v112.RK45,
        protocol_sha256=core.sha(EX/'protocol.json'), reference=str(ref.relative_to(ROOT)), reference_info=info, eop=eop,
        TLE=selected, GCRS_si=state.tolist(), TEME_si=np.r_[p[0], v[0]].tolist(), initial_sha256=v112.digest(state),
        frozen_driver=asdict(driver), driver_sha256=drivers.sha256, required_centered81=81, required_3h_ap_slots=20,
        mass_kg=400, cd=2.2, area_m2=1, wind='zero ITRS', model='NRLMSISE-00 version=0',
        propagation_s=21600, output_step_s=60, initial_conversion_s=conversion, preparation_s=time.perf_counter()-tick,
        assets={str(p.relative_to(ROOT)):core.sha(p) for p in assets}))


def prepare(w):
    status = dict(B0='BLOCKED', B3='BLOCKED', B4='BLOCKED')
    try:
        prepare_config(w)
        status.update(B0='ADMITTED', B3='ADMITTED')
        v114.calibrate(w)
        status['B4'] = 'ADMITTED'
    except Exception:
        status['reason'] = traceback.format_exc().replace(str(ROOT)+'/', '')
    core.dump(safe(w.ex/'admission.json'), status)
    print(w.day, status, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=('freeze', 'download', 'prepare', *v114.METHODS, 'probe', 'short', 'P0', 'P2'))
    p.add_argument('day', nargs='?', choices=DAYS)
    a = p.parse_args()
    if a.command == 'freeze':
        freeze()
    elif a.command in ('probe', 'short', 'P0', 'P2'):
        from swarm_frame_benchmark_v116 import run
        run(a.command)
    else:
        if not a.day:
            p.error('This command requires a window date')
        choose_workspace()
        w = v114.Window(a.day)
        if a.command == 'download':
            download(w)
        elif a.command == 'prepare':
            prepare(w)
        elif core.read_json(w.ex/'admission.json')[a.command] == 'ADMITTED':
            core.configure_time_data()
            v114.run_method(w, a.command)
        else:
            print('BLOCKED', w.day, a.command, flush=True)


if __name__ == '__main__':
    main()
