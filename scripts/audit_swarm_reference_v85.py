"""Fetch only the six predeclared ESA assets, without credentials or redirects."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import stat
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, build_opener
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'experiments/thermosphere_swarm_reference_quality_v85'
DATA = ROOT / 'data/raw/swarm_a_reference_v85'
HOST = 'https://swarm-diss.eo.esa.int/?'
DAYS = ('20210621', '20220621')
FAMILIES = ('SP3ACOM', 'SP3AVAL', 'DNSAVAL')
PIN = ROOT / 'experiments/thermosphere_swarm_product_independence_v84/official_catalogue_receipts.json'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(limit, **query):
    with build_opener(NoRedirect()).open(HOST + urlencode(query), timeout=20) as response:
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError('Response exceeds byte limit')
        return response.status, data


def write_original(path, data):
    if path.resolve() != path:
        raise ValueError('Unsafe output path')
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError('Existing original differs')
        return
    with path.open('xb') as stream:
        stream.write(data)


def acquire(family, pin):
    listing = pin[family]
    matches = {}
    for pos in range(0, 6300, 700):
        _, raw = request(420000, do='list', maxfiles=700, pos=pos, file=listing['folder'])
        doc = json.loads(raw)
        if doc['success'] is not True:
            raise ValueError('Catalogue did not succeed')
        entries = next(value for value in doc.values() if isinstance(value, list))
        for day in DAYS:
            expected, = listing['exact_days'][day]
            for entry in entries:
                if (entry['name'], entry['path'], entry['size']) == (
                    expected['name'], expected['path'], expected['bytes']
                ):
                    matches[day] = (expected, sha256(raw).hexdigest())
        if len(matches) == len(DAYS) or len(entries) < 700:
            break
    results = []
    for day in DAYS:
        expected, = listing['exact_days'][day]
        row = dict(day=day, family=family, **expected, listing_sha256='', http='', received_bytes='',
                   sha256='', status='NO_EXACT_CATALOGUE_MATCH', members=[])
        results.append(row)
        if day not in matches:
            continue
        _, row['listing_sha256'] = matches[day]
        try:
            status, payload = request(expected['bytes'], do='download', file=expected['path'])
            row.update(http=status, received_bytes=len(payload))
            if status != 200 or len(payload) != expected['bytes']:
                raise ValueError('Unexpected HTTP status or byte count')
            row['sha256'] = sha256(payload).hexdigest()
            with ZipFile(BytesIO(payload)) as archive:
                members = archive.infolist()
                if sum(item.file_size for item in members) > 16 * 1024**2:
                    raise ValueError('Archive exceeds uncompressed-size limit')
                names = set()
                for item in members:
                    name = PurePosixPath(item.filename)
                    mode = item.external_attr >> 16
                    if (len(name.parts) != 1 or name.name in ('.', '..', '') or '\\' in item.filename
                        or name.name in names or item.is_dir() or item.flag_bits & 1
                        or stat.S_IFMT(mode) not in (0, stat.S_IFREG)):
                        raise ValueError('Unsafe or duplicate archive member')
                    names.add(name.name)
                if archive.testzip() is not None:
                    raise ValueError('ZIP CRC failure')
                write_original(DATA / 'original' / expected['name'], payload)
                target = DATA / 'extracted' / expected['name'][:-4]
                if target.resolve() != target:
                    raise ValueError('Unsafe staging path')
                target.mkdir(exist_ok=True)
                for item in members:
                    data = archive.read(item)
                    write_original(target / item.filename, data)
                    row['members'].append(dict(name=item.filename, bytes=item.file_size,
                        compressed_bytes=item.compress_size, crc32=f'{item.CRC:08x}',
                        sha256=sha256(data).hexdigest()))
            row['status'] = 'ARCHIVE_PASS'
        except HTTPError as error:
            row.update(http=error.code, status='HTTP_BLOCKED')
        except (ValueError, OSError) as error:
            row['status'] = str(error)
    return results


def main():
    pin = json.loads(PIN.read_text())
    with ThreadPoolExecutor(3) as pool:
        batches = pool.map(lambda family: acquire(family, pin), FAMILIES)
        rows = [row for batch in batches for row in batch]
    (OUT / 'archive_receipts.json').write_text(json.dumps(rows, indent=2) + '\n')
    with (OUT / 'target_asset_manifest.csv').open('w', newline='') as stream:
        fields = [key for key in rows[0] if key != 'members']
        writer = csv.DictWriter(stream, fields, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
