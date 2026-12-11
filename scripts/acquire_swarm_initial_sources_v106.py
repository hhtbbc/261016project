"""Bound the official MOD inquiry to the exact two Swarm-A days."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import zipfile

from prepare_fourcastden_swarm_observation_v1 import bounded_get

ROOT = Path(__file__).resolve().parents[1]
TAG = 'swarm_initial_state_comparison_v106'
RAW = ROOT/'data/raw'/TAG
EX = ROOT/'experiments'/TAG
BASE = 'https://swarm-diss.eo.esa.int/?'
BUDGET = 12*2**20


def query(folder):
    return BASE+urlencode(dict(do='list',maxfiles=10000,pos=0,file=folder))


def listing():
    url = query('swarm/Level1b/Latest_baselines/MODx_SC/Sat_A')
    snapshot = RAW/'MOD_listing.json'
    if not snapshot.exists():
        bounded_get(url,snapshot,4*2**20)
    payload = json.loads(snapshot.read_bytes())
    if not payload.get('success'):
        raise ValueError('Official MOD listing failed')
    return url, snapshot, payload['results']


def archive(target):
    name = target['name']
    if name!=Path(name).name:
        raise ValueError('Unsafe product name')
    path = RAW/name
    url = BASE+urlencode(dict(do='download',file=target['path']))
    receipt = bounded_get(url,path,target['size'],expected=target['size'])
    members = {}
    with zipfile.ZipFile(path) as package:
        records = package.infolist()
        if sum(x.file_size for x in records)>32*2**20 or package.testzip() is not None:
            raise ValueError('Invalid MOD archive')
        for item in records:
            ext = Path(item.filename).suffix.lower()
            if ext not in ('.hdr','.sp3'):
                continue
            if Path(item.filename).name!=item.filename or Path(item.filename).stem!=Path(name).stem or ext in members:
                raise ValueError('Unexpected MOD ZIP member')
            data = package.read(item)
            with (RAW/item.filename).open('xb') as handle:
                handle.write(data)
            members[ext]=dict(name=item.filename,bytes=len(data),crc32=f'{item.CRC:08x}',
                              sha256=hashlib.sha256(data).hexdigest())
    if set(members)!={'.hdr','.sp3'}:
        raise ValueError('MOD archive missing HDR or SP3')
    return dict(url=url,archive_sha256=receipt['SHA256'],archive_bytes=receipt['bytes'],
                listing_mtime_unix=target['mtime'], members=members)


def probe_fast():
    """One bounded listing per candidate directory; no Fast product downloads."""
    folders=('swarm/Fast','swarm/Fast/MODx_SC/Sat_A','swarm/Fast/Level1b/MODx_SC/Sat_A')
    limit=512*1024
    for i,folder in enumerate(folders):
        output=RAW/f'fast_probe_{i}.json'
        if output.exists():
            continue
        url=query(folder)
        try:
            with urlopen(url,timeout=12) as response:
                raw=response.read(limit+1)
            if len(raw)>limit:
                raise ValueError('Bounded listing limit')
            result=json.loads(raw)
            rows=result.get('results',[])
            matches=[{k:x[k] for k in ('name','path') if k in x} for x in rows
                     if x.get('is_dir') or any(day in x.get('name','') for day in ('20230104T','20230324T'))]
            info=dict(url=url,returned_bytes=len(raw),success=result.get('success'),
                      count=len(rows),matches=matches[:22])
        except (ValueError,OSError) as error:
            info=dict(url=url,failure=str(error))
        with output.open('x') as out:
            json.dump(info,out)


def main():
    url, snapshot, targets = listing()
    options={}
    for day in ('20230324','20230104'):
        wanted=f'SW_OPER_MODA_SC_1B_{day}T000000_{day}T235959_0601.ZIP'
        match=[row for row in targets if row['name']==wanted]
        if len(match)==1:
            options[day]=match[0]
    if snapshot.stat().st_size+sum(row['size'] for row in options.values())>BUDGET:
        raise ValueError('MOD acquisition exceeds cap')
    receipts={}
    for day,target in options.items():
        try:
            receipts[day]=archive(target)
        except (OSError,ValueError,zipfile.BadZipFile) as error:
            receipts[day]=dict(status='NOT_AVAILABLE',reason=str(error))
    with (EX/'MOD_acquisition_receipt.json').open('x') as handle:
        json.dump(dict(listing_url=url, listing_bytes=snapshot.stat().st_size,
                       listing_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                       archive_budget_bytes=BUDGET,dates=receipts),handle,indent=2)
    probe_fast()
    print(receipts,flush=True)


if __name__=='__main__':
    main()
