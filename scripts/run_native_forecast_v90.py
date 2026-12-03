"""V90 entry point. The only forecast/scoring data constructed here are synthetic."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import resource
import time
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from netCDF4 import Dataset, num2date

from evaluation.native_forecast_v90 import (
    History, LAT, LEADS, METHODS, SHAPE, SYNTHETIC, evaluate_event, macro_log_rmse, predict,
)
from evaluate_locked_events_v64 import score

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'experiments'
V51 = EXP / 'thermosphere_summer_spinup_add7_execution_v51'
V50 = EXP / 'thermosphere_summer_spinup_add7_v50'
V82 = EXP / 'thermosphere_mainline_swarm_readiness_v82'
V83 = EXP / 'thermosphere_esa_0504_sp3_mainline_v83'
V85 = EXP / 'thermosphere_swarm_reference_quality_v85'
OUT = EXP / 'thermosphere_mainline_engineering_v90'
DATE = datetime(2022, 6, 21, tzinfo=timezone.utc)
H = timedelta(hours=1)
OFFSETS = (-3, -2, -1, -23, -21, -18)
EVENT = 'synthetic:2022-engineering'


def load(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open('rb') as stream:
        hashed = sha256()
        for block in iter(lambda: stream.read(1024**2), b''):
            hashed.update(block)
    return hashed.hexdigest()


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write_json(out, name, value):
    (out / name).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def table(out, name, records):
    with (out / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def assets(out):
    rowlist, by_role = [], {}
    manifest = load(V51 / 'publication_SHA256.json')
    cfg = load(V50 / 'configuration.json')
    plan = load(V50 / 'paired_plan.json')
    start = datetime.fromisoformat(cfg['windows']['start'])
    for role, folder, seed in zip(('A','B'), plan['work_directories'], cfg['seeds']):
        receipt = V51 / f'engineering_{role}.json'
        claim = V51 / f'claim_{role}.json'
        for path in (receipt, claim):
            require(digest(path) == manifest[str(path.relative_to(ROOT))], 'V51 publication SHA')
        r = load(receipt)
        require(load(claim)['run_id'] == r['run_id'] and r['engineering'] == 'PASS',
                'V51 run identity')
        require(digest(V50 / seed['readonly_copy']) == seed['SHA256'] == r['source_sha256'],
                'V51 initial source identity')
        require(digest(V50 / 'gpi_2022_summer_add7_candidate_v50.nc') == r['gpi_sha256'],
                'V51 GPI identity')
        require(digest(V50 / folder / 'input.inp') == r['input_sha256'], 'V51 INPUT identity')
        require(len(r['files']) == 47 and r['secondary_hours'] == 552 and r['steps'] == 33120,
                'V51 receipt record count')
        times = set()
        for f in r['files']:
            path = V50 / folder / f['file']
            require(path.resolve() == path and path.is_file() and path.stat().st_size == f['bytes'],
                    'V51 output presence and size')
            require(f['SHA256'] == r['outputs_sha256'][f['file']], 'V51 volume manifest identity')
            first = datetime.fromisoformat(f['first_UTC'].replace('Z','+00:00'))
            last = datetime.fromisoformat(f['last_UTC'].replace('Z','+00:00'))
            require(first + (f['records']-1)*H == last, 'V51 receipt cadence')
            secondary = path.name.startswith('secondary')
            if secondary:
                times.update(first+i*H for i in range(f['records']))
            inspected = secondary and first < DATE + 24*H and last >= DATE - 23*H
            den_dims = den_units = zg_units = ''
            if inspected:
                with Dataset(path, 'r') as ds:
                    # Only time and coordinate variables are indexed. DEN/ZG are header-only.
                    require(tuple(len(ds.dimensions[d]) for d in ('ilev','lat','lon')) == SHAPE,
                            'V83 native shape')
                    den, zg = ds.variables['DEN'], ds.variables['ZG']
                    den_dims, den_units, zg_units = ':'.join(den.dimensions), den.units, zg.units
                    require(den.dimensions == zg.dimensions == ('time','ilev','lat','lon')
                            and (den_units,zg_units)==('g/cm3','cm'), 'DEN/ZG geometry and units')
                    for name, expected in [('lat',LAT), ('lon',np.arange(-180,180,5)),
                                           ('ilev',np.arange(-7,7.5,.5))]:
                        require(np.array_equal(ds[name][:],expected), 'Native coordinate axis '+name)
                    t = ds['time']
                    decoded = num2date(t[:], t.units, only_use_cftime_datetimes=False)
                    require([d.replace(tzinfo=timezone.utc) for d in decoded] ==
                            [first+i*H for i in range(f['records'])], 'UTC metadata and receipt differ')
            rowlist.append(dict(role=role, run_id=r['run_id'], start_UTC=start.isoformat(),
                file=str(path.relative_to(ROOT)), bytes=f['bytes'], records=f['records'],
                first_UTC=first.isoformat(), last_UTC=last.isoformat(),
                receipt_volume_SHA256=f['SHA256'], receipt_SHA256=manifest[str(receipt.relative_to(ROOT))],
                seed=Path(seed['source']).name, seed_SHA256=r['source_sha256'],
                GPI_SHA256=r['gpi_sha256'], ELF_receipt_SHA256=r['model_sha256'],
                checked='HEADER_AND_RECEIPT' if inspected else 'PRESENCE_SIZE_AND_RECEIPT',
                engineering=r['engineering'], full_physics='FAIL_V51_V52', DEN_dimensions=den_dims,
                DEN_unit=den_units, ZG_unit=zg_units))
        require(times == {start+i*H for i in range(1,553)}, 'V51 complete hourly index')
        by_role[role] = times
    table(out,'v51_existing_asset_inventory.csv',rowlist)
    return by_role


def alignment(out, times):
    meta = next(r for r in read_csv(V82/'independent_date_metadata.csv') if r['date']=='2022-06-21')
    mod = next(r for r in read_csv(V83/'sp3_0301_common_epoch_match.csv') if r['date']==meta['date'])
    com = next(r for r in read_csv(V85/'sp3com_0201_header_audit.csv') if r['day']=='20220621')
    quality = next(r for r in read_csv(V85/'sp3aval_0201_quality_summary.csv') if r['date']==meta['date'])
    require(quality['release']=='0201' and quality['admission']=='CONDITIONAL_COM_REFERENCE',
            'SP3AVAL metadata does not establish a conditional 0201 reference')
    require(int(meta['flag0'])==int(meta['records'])==int(mod['common_exact_UTC'])==2880
            and int(meta['cadence_s'])==30 and com['DNSAPOD_30s_exact_UTC_matches']=='0',
            'Observation and orbit receipt mismatch')
    lo, hi = (datetime.fromisoformat(com[k]).replace(tzinfo=timezone.utc)
              for k in ('UTC_first','UTC_last'))
    rows = []
    for hour in range(24):
        target = DATE+hour*H
        for lead in LEADS:
            cut = target-lead*H
            elapsed = (target-lo).total_seconds()
            left = lo + timedelta(seconds=elapsed//10*10)
            right = left + timedelta(seconds=10)
            offsets = (-3,-2,-1,lead-24,lead)
            available = all(cut+h*H in times[r] for r in times for h in offsets)
            in_bounds = lo <= left <= target <= right <= hi
            rows.append(dict(sample_id=f'20220621_{hour:02d}Z_h{lead:02d}', target_UTC=target.isoformat(),
                cutoff_UTC=cut.isoformat(), lead_hours=lead, last_input_elapsed_hours=lead+1,
                history_UTC='|'.join((cut+h*H).isoformat() for h in offsets[:3]),
                daily_UTC=(cut+(lead-24)*H).isoformat(), V51_A_B_time_support=available,
                DNS0301_status='EXACT_VALID_TIME_RECEIPT', SP3_0504_status='EXACT_TIME_RECEIPT',
                SP3ACOM_0201_left_UTC=left.isoformat() if in_bounds else '',
                SP3ACOM_0201_right_UTC=right.isoformat() if in_bounds else '',
                SP3ACOM_0201_status='BRACKET_ONLY' if in_bounds else 'REJECT_OUT_OF_RANGE',
                branch_status='METADATA_ONLY' if available and in_bounds else 'REJECT_OUT_OF_RANGE'))
    require(all(r['branch_status']=='METADATA_ONLY' for r in rows), 'Engineering alignment incomplete')
    table(out,'2022_metadata_time_alignment.csv',rows)


def synthetic(spec):
    require(spec.get('role') == SYNTHETIC and
            0 < spec['top_density_kg_m3'] <= spec['bottom_density_kg_m3'] < 1 and
            0 <= spec['longitude_amplitude'] < 1, 'Invalid synthetic generator specification')
    height = np.geomspace(spec['bottom_density_kg_m3'],spec['top_density_kg_m3'],29)[:,None,None]
    j = np.arange(72)
    def field(hour):
        return height * (1+spec['longitude_amplitude']*np.cos(2*np.pi*(j+3*hour)/72)) * np.exp(.01*hour)
    return lambda h: np.broadcast_to(field(h), SHAPE).copy()


def worker_parity(out, history, predictions):
    """Replay the unchanged V69 worker on the same synthesized anchors."""
    src = ROOT / 'scripts/baseline_worker_v69.c'
    names = ('Persistence','LogLinear','LocalTimePersistence','DailyPersistence','LT-AlignedDampedTrend')
    with tempfile.TemporaryDirectory(dir=out) as temp:
        jail = Path(temp)
        jail.chmod(0o755)  # V69 reads staged synthetic inputs after dropping privileges.
        np.stack([history.read(h) for h in (-3,-2,-1)]).tofile(jail/'anchors.txt')
        np.stack([history.read(h-24) for h in LEADS]).tofile(jail/'daily.bin')
        subprocess.run(['/usr/bin/gcc','-static','-O2','-ffp-contract=off','-Wall','-Wextra',
                        '-Werror',str(src),'-lm','-o',str(jail/'worker')],
                       env={'PATH':'/usr/bin:/bin','TMPDIR':temp},check=True,timeout=45)
        raw = subprocess.check_output([str(jail/'worker'),temp],timeout=20)
    values = np.frombuffer(raw,dtype=np.float64).reshape(5,3,*SHAPE)
    expected = np.stack([[predictions[m][h] for h in LEADS] for m in names])
    np.testing.assert_allclose(expected, values, rtol=3e-14, atol=0)
    receipt = dict(methods=names, compared_cells=values.size,
                maximum_relative_delta=float(np.max(abs(expected/values-1))),
                source_SHA256=digest(src))
    forecasts = {method:dict(zip(LEADS, fields)) for method, fields in zip(names, values)}
    return receipt, forecasts


def run(out, spec, parity):
    began = time.monotonic()
    protocol = V83 / 'forecast_protocol_freeze.json'
    require(digest(protocol) == '962a9ca97afc121b587b0f75227fe779c69270e2e0042ddf197a7e07d96ebc6e',
            'Frozen V83 digest mismatch')
    p = load(protocol)
    require(p['input_offsets_hours']==[-3,-2,-1] and tuple(p['output_leads_hours'])==LEADS
            and tuple(p['grid']['shape_ilev_lat_lon'])==SHAPE, 'V83 protocol mismatch')
    # Metadata selects a supported cutoff. Synthetic labels are constructed after prediction.
    alignment(out, assets(out))
    matched = next(r for r in read_csv(out/'2022_metadata_time_alignment.csv')
                   if r['sample_id']=='20220621_13Z_h01')
    cutoff = datetime.fromisoformat(matched['cutoff_UTC'])
    field = synthetic(spec)
    reads = []
    def history_load(event, utc):
        hour = (utc-cutoff)/H
        require(event==EVENT and hour in OFFSETS,'History-only synthetic loader')
        reads.append(hour)
        return field(hour), 'kg/m3'
    history = History(cutoff, EVENT, SYNTHETIC, frozenset(OFFSETS), history_load)
    predictions, missing = predict(history)
    primary_read_offsets = reads.copy()
    replay = 'NOT_REQUESTED'
    if parity:
        replay, worker_forecasts = worker_parity(out,history,predictions)
        predictions.update(worker_forecasts)
    labels = {h:field(h) for h in LEADS}
    packet = (cutoff,labels,predictions,missing)
    rows = list(evaluate_event(EVENT,[packet],p['native_metrics']['low_density_p5_kg_m3'],score))
    table(out,'synthetic_metrics.csv',rows)
    table(out,'synthetic_event_macro.csv',list(macro_log_rmse(rows)))
    result = dict(data_role=SYNTHETIC, model_target_DEN_reads=0, Swarm_density_reads=0,
                  matched_metadata_rows=72, synthetic_metric_rows=len(rows),
                  forecast_count=len(METHODS)*len(LEADS), history_offsets=primary_read_offsets,
                  protocol_SHA256=digest(protocol), V69_worker_replay=replay)
    self_usage = resource.getrusage(resource.RUSAGE_SELF)
    child_usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    result.update(wall_seconds=time.monotonic()-began,
                  cpu_seconds=sum(x.ru_utime+x.ru_stime for x in (self_usage,child_usage)),
                  peak_single_process_RSS_KiB=max(self_usage.ru_maxrss,child_usage.ru_maxrss))
    write_json(out,'synthetic_workflow_receipt.json',result)
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--example',type=Path,default=OUT/'synthetic_input_example.json')
    parser.add_argument('--v69-worker-parity',action='store_true',
                        help='compile and run the original static V69 worker, requires local chroot privileges')
    args = parser.parse_args()
    out = args.output.resolve()
    require(out.is_relative_to(OUT) and OUT.resolve()==OUT, 'Use a V90 output directory in the project')
    out.mkdir(parents=True,exist_ok=True)
    run(out, load(args.example), args.v69_worker_parity)


if __name__=='__main__':
    main()
