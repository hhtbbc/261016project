"""Bounded, catalogue-driven ESA acquisition for the V118 target date."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TAG = 'swarm_maneuver_evidence_v118'
RAW, EX, RES = (ROOT / folder / TAG for folder in ('data/raw', 'experiments', 'results'))
AUX = 'SW_OPER_AUXAORBMAN_20140115T115151_20260731T060336_0732'
DAY = '20260721'
DISS = 'https://swarm-diss.eo.esa.int/?'
NATIVE = 'https://ds.highway.esa.int/stac/native/'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    if path.resolve() != path or not path.is_relative_to(ROOT):
        raise ValueError('Require non-symlink project-local output')
    with path.open('xb') as out:
        out.write(data)


def dump(path, rows):
    write(path, (json.dumps(rows, indent=2, ensure_ascii=False, allow_nan=False)+'\n').encode())


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def fetch(url, name, cap, expected=None):
    start = utc_now()
    rec = dict(url=url, request_UTC=start)
    try:
        with urlopen(url, timeout=40) as r:
            rec.update(http_status=r.status, final_url=r.url)
            data = r.read(cap+1)
        rec.update(received_complete_UTC=utc_now(), bytes=len(data), SHA256=hashlib.sha256(data).hexdigest())
        if len(data)>cap or (expected is not None and len(data)!=expected):
            raise ValueError('Response outside byte limit or catalogue size')
        path = RAW/name
        write(path, data)
        rec['raw_path'] = str(path.relative_to(ROOT))
        return data, rec
    except (OSError, ValueError) as err:
        rec.update(error=str(err), http_status=rec.get('http_status', getattr(err, 'code', None)))
        return None, rec


def parse_catalog(payload, product, day=DAY):
    doc = json.loads(payload)
    if doc['success'] is not True or doc.get('more'):
        raise ValueError('Incomplete directory result')
    return [item for item in doc['results'] if item['name'].startswith(f'SW_OPER_{product}_2__') and
            item['name'].split('_')[-2].startswith(day+'T') and not item.get('is_dir')]


def list_url(folder):
    return DISS+urlencode(dict(do='list', file=folder, maxfiles=10000, pos=0))


def orbit(family, folder):
    key = family.lower()
    payload, receipt = fetch(list_url(folder), key+'_catalog.json', 4*2**20)
    result = {'directory': receipt, 'status': 'CATALOGUE_UNAVAILABLE'}
    if payload is None:
        return result
    candidates = parse_catalog(payload, family)
    result.update(matches=candidates, status='NO_EXACT_MATCH')
    if len(candidates) != 1:
        return result
    item, = candidates
    name = item['name']
    if item['path'] != folder+'/'+name or Path(name).name != name or not name.endswith('.ZIP'):
        raise ValueError('Unverified catalogue member name')
    data, get = fetch(DISS+urlencode(dict(do='download', file=item['path'])), name,
                      8*2**20, item['size'])
    result.update(download=get, status='DOWNLOAD_BLOCKED')
    if data is None:
        return result
    members = []
    with ZipFile(RAW/name) as z:
        entries = z.infolist()
        if sum(e.file_size for e in entries)>24*2**20 or z.testzip() is not None:
            raise ValueError('Archive size/CRC failure')
        for entry in entries:
            if Path(entry.filename).name != entry.filename or not entry.filename.startswith(Path(name).stem):
                raise ValueError('Unexpected archive member')
            target = RAW/entry.filename
            write(target,z.read(entry))
            members.append(dict(name=entry.filename, bytes=entry.file_size, SHA256=sha(target),
                                crc32=f'{entry.CRC:08x}'))
    result.update(status='DOWNLOADED_CRC_CHECKED', members=members)
    return result


def main():
    if (EX/'acquisition.json').exists():
        raise FileExistsError('A final acquisition receipt already exists; retain and verify the originals')
    dirs = dict(root='swarm', l1='swarm/Level1b', entire='swarm/Level1b/Entire_mission_data',
                latest='swarm/Level1b/Latest_baselines', pod='swarm/Level2daily/Latest_baselines/POD',
                kin='swarm/Level2daily/Latest_baselines/POD/KIN', val='swarm/Level2daily/Latest_baselines/POD/VAL')
    for key, folder in dirs.items():
        if not (RAW/(key+'.json')).is_file():
            url = DISS+urlencode(dict(do='list', file=folder, maxfiles=1000, pos=0))
            data, request = fetch(url,key+'.json',2*2**20)
            if data is None:
                dump(EX/'directory_failure.json',request)
                raise ValueError('Official parent directory retrieval failed')
    targets = [('SP3AKIN', 'kin'), ('SP3AVAL', 'val')]
    def retrieve(pair):
        family, key = pair
        parent = json.loads((RAW/(key+'.json')).read_text())
        sat, = (r for r in parent['results'] if r['name']=='Sat_A' and r['is_dir'])
        return family, orbit(family, sat['path'])
    with ThreadPoolExecutor(2) as pool:
        results = dict(pool.map(retrieve, targets))
    native, anchor = fetch(NATIVE, 'stac_native.json', 3*2**20)
    stac_links = [link for link in json.loads(native)['links'] if any(
        word in (link.get('href') or '').upper() for word in ('ORBMAN','SP3','STRXATT','SC_XDYN'))] if native else []
    audited = {}
    for key, folder in dirs.items():
        raw = RAW/(key+'.json')
        content = json.loads(raw.read_text())
        audited[key] = dict(url=DISS+urlencode(dict(do='list',file=folder,maxfiles=1000,pos=0)),
            http_status=200, success=content['success'], SHA256=sha(raw), bytes=raw.stat().st_size,
            entries=[x['path'] for x in content['results']])
    results['AUXAORBMAN'] = dict(exact_id=AUX, status='NOT_LISTED_IN_QUERIED_PUBLIC_PATHS',
        raw_file_acquired=False, raw_format=None, product_Hdr=None,
        access_interpretation='No matched public entry. Access restriction versus internal archive was not established.',
        DISS=audited, native_STAC=anchor, STAC_matching_collection_links=stac_links)
    dump(EX/'acquisition.json',results)


if __name__ == '__main__':
    main()
