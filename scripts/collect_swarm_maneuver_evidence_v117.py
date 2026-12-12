"""Retrieve the two official July 21 platform products at frozen catalogue identities."""
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile

from run_swarm_nonadjacent_validation_v116 import ROOT, core, safe

TAG = 'swarm_initial_state_diagnosis_v117'
RAW = ROOT/'data/raw'/TAG
EX = ROOT/'experiments'/TAG
CATALOG = ROOT/'data/raw/swarm_operational_initial_state_v107'
PRODUCTS = {'SC_ADYN': 'SC_xDYN', 'STRAATT': 'STRxATT'}


def acquire(product, family):
    path = CATALOG/f'swarm_Level1b_Latest_baselines_{family}_Sat_A.json'
    listing = core.read_json(path)
    if not listing['success'] or listing.get('more'):
        raise ValueError('Incomplete archived catalogue')
    name = f'SW_OPER_{product}_1B_20260721T000000_20260721T235959_0602.CDF.ZIP'
    item, = (r for r in listing['results'] if r['name'] == name)
    if not 0 < item['size'] < 5_000_000 or not item['path'].startswith(
            f'swarm/Level1b/Latest_baselines/{family}/Sat_A/'):
        raise ValueError('Unexpected official product identity')
    source = 'https://swarm-diss.eo.esa.int/?'+urlencode(dict(do='download', file=item['path']))
    archive = safe(RAW/name)
    start = datetime.now(timezone.utc).isoformat()
    with urlopen(source, timeout=45) as response:
        payload = response.read(item['size']+1)
        status = response.status
    if len(payload) != item['size'] or status != 200:
        raise ValueError('Response size/status does not match frozen catalogue')
    with archive.open('xb') as out:
        out.write(payload)
    with ZipFile(archive) as z:
        entries = z.infolist()
        entry, = (e for e in entries if e.filename.lower().endswith('.cdf'))
        if (not entry.filename.startswith(name.split('.CDF')[0]) or
                sum(e.file_size for e in entries) > 40*2**20 or z.testzip() is not None):
            raise ValueError('Archive failed product/CRC check')
        cdf = safe(RAW/entry.filename)
        with cdf.open('xb') as out:
            out.write(z.read(entry))
    return dict(url=source, request_start_UTC=start, received_UTC=datetime.now(timezone.utc).isoformat(),
                http_status=status, path=str(archive.relative_to(ROOT)), bytes=archive.stat().st_size,
                zip_SHA256=core.sha(archive), catalogue_SHA256=core.sha(path), file_version='0602',
                cdf_path=str(cdf.relative_to(ROOT)), cdf_SHA256=core.sha(cdf), crc32=f'{entry.CRC:08x}')


if __name__ == '__main__':
    receipts = {}
    for product, family in PRODUCTS.items():
        try:
            receipts[product] = acquire(product, family)
        except (OSError, ValueError, RuntimeError) as exc:
            receipts[product] = dict(status='NOT_AVAILABLE', error=str(exc))
    core.dump(safe(EX/'platform_download.json'), receipts)
