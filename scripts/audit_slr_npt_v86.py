"""Fetch two exact EDC daily granules and retain only authorized station sessions."""
import csv
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'experiments/thermosphere_slr_zg_reference_v86'
LOCAL = ROOT/'data/raw/swarm_a_slr_v86'
PINS = ((2021, 10188, {7090}), (2022, 45885, {7090,7105,7840,1893,7110,7841,7824,1873}))


def sessions(raw, year, allowed):
    for chunk in re.split(rb'(?im)(?=^h1\s)', raw):
        if not chunk.strip():
            continue
        records = [line.split() for line in chunk.decode('ascii').splitlines() if line.strip()]
        by_type = {}
        for record in records:
            by_type.setdefault(record[0].lower(), []).append(record)
        h1, h2, h3, h4 = [by_type[c][0] for c in ('h1','h2','h3','h4')]
        assert h1[1].upper() == 'CRD' and int(h1[2]) == 1 and int(h3[2]) == 1306702
        station = int(h2[2])
        if station not in allowed:
            yield station, None, None
            continue
        assert tuple(map(int,h4[2:5])) == (year,6,21), h4
        obs = by_type.get('11', [])
        assert obs, h4
        assert all(0 <= float(row[1]) < 86400 and float(row[2]) > 0 for row in obs)
        yield station, chunk, dict(date=f'{year}-06-21', station=station, CRD=1,
            UTC_H4_start=' '.join(h4[2:8]), UTC_H4_end=' '.join(h4[8:14]),
            normal_points=len(obs), seconds_of_day_min=min(float(x[1]) for x in obs),
            seconds_of_day_max=max(float(x[1]) for x in obs),
            H4_data_release_and_flags=' '.join(h4[14:]),
            epoch_event_codes='/'.join(sorted({x[4] for x in obs})),
            C0_records=len(by_type.get('c0',[])), calibration_records=sum(len(by_type.get(c,[])) for c in ('40','41')),
            weather_records=len(by_type.get('20',[])), session_statistics_records=len(by_type.get('50',[])))


def main():
    assert LOCAL.resolve() == LOCAL
    LOCAL.mkdir(exist_ok=True)
    manifest, stats = [], []
    for year, expected, allowed in PINS:
        day = f'{year}0621'
        url = f'https://edc.dgfi.tum.de/pub/slr/data/npt_crd/swarma/{year}/swarma_{day}.npt'
        with urlopen(url, timeout=15) as response:
            status = response.status
            raw = response.read(expected+1)
        assert status == 200 and len(raw) == expected
        kept, incoming = [], set()
        for station, chunk, meta in sessions(raw, year, allowed):
            incoming.add(station)
            if meta:
                kept.append(chunk)
                stats.append(meta)
        assert kept
        data = b''.join(kept)
        path = LOCAL/f'swarma_{day}_selected_station_sessions.crd'
        assert path.resolve() == path
        if path.exists():
            assert path.read_bytes() == data
        else:
            with path.open('xb') as stream:
                stream.write(data)
        manifest.append(dict(day=day,url=url,http=status,archive_bytes=len(raw),
            archive_sha256=hashlib.sha256(raw).hexdigest(), archive_type='daily CRD1 normal points',
            local_selected_file=path.name, selected_sha256=hashlib.sha256(data).hexdigest(),
            selected_bytes=len(data), stations_retained=sorted(incoming&allowed),
            archive_other_station_count=len(incoming-allowed), daily_original_saved=False,
            selected_sessions=len(kept)))
    (OUT/'slr_raw_data_receipts.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with (OUT/'slr_station_session_inventory.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,stats[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(stats)


if __name__ == '__main__':
    main()
