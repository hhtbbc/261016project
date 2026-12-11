"""Retrieve a bounded EGM2008 prefix and audit against the degree-40 source."""
import hashlib
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TAG = 'swarm_high_degree_gravity_v105'
EX = ROOT / 'experiments' / TAG
RAW = ROOT / 'data/raw' / TAG
MAX_BYTES = 450560


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse_coefficients(data, degree):
    header, body = data.decode('ascii').split('end_of_head', 1)
    meta = dict(line.split() for line in header.splitlines() if len(line.split()) == 2)
    if (meta['modelname'], float(meta['earth_gravity_constant']), float(meta['radius']),
        meta['norm'], meta['tide_system']) != ('EGM2008', 3.986004415e14, 6378136.3,
                                              'fully_normalized', 'tide_free'):
        raise ValueError('Unexpected EGM2008 header')
    coefficients = {}
    expected = {(n, m) for n in range(degree + 1) if n != 1 for m in range(n + 1)}
    for line in body.splitlines():
        fields = line.split()
        if not fields or fields[0] != 'gfc':
            continue
        n, m = map(int, fields[1:3])
        if n > degree:
            continue
        if (n, m) not in expected or (n, m) in coefficients or len(fields) != 7:
            raise ValueError(f'Invalid coefficient at {(n, m)}')
        coefficients[n, m] = tuple(float(value.lower().replace('d', 'e')) for value in fields[3:5])
    if coefficients.keys() != expected or coefficients[0, 0] != (1., 0.):
        raise ValueError(f'Incomplete degree {degree} coefficient triangle')
    return coefficients, meta


def trim(data, degree):
    marker = re.search(rb'^gfc\s+' + str(degree).encode() + rb'\s+' + str(degree).encode()
                       + rb'\s+[^\n]+\n', data, flags=re.M)
    if marker is None:
        raise ValueError(f'Terminal coefficient {degree}, {degree} missing')
    return data[:marker.end()]


def main():
    old_receipt = json.loads((ROOT / 'configs/egm2008_degree40_source.json').read_text())
    old = (ROOT / 'data/raw/gravity_sources/EGM2008_DEG40_PREFIX.gfc').read_bytes()
    if sha(old) != old_receipt['sha256']:
        raise ValueError('Frozen degree-40 source SHA mismatch')
    transfer = dict(url=old_receipt['url'], read_budget_bytes=MAX_BYTES, local_prefix_sha256=sha(old))
    try:
        request = urllib.request.Request(old_receipt['url'], headers={
            'Range': f'bytes=0-{MAX_BYTES-1}', 'Accept-Encoding': 'identity'})
        with urllib.request.urlopen(request, timeout=30) as response:
            content_range = response.headers.get('Content-Range')
            transfer.update(status=response.status, content_range=content_range)
            if response.status == 206:
                match = re.fullmatch(r'bytes 0-(\d+)/(\d+)', content_range or '')
                if not match or int(match[1]) != MAX_BYTES-1 or int(match[2]) <= MAX_BYTES:
                    raise ValueError('Incorrect Content-Range')
            elif response.status != 200 or content_range is not None:
                raise ValueError('Unexpected HTTP response')
            if response.headers.get('Content-Encoding', 'identity') != 'identity':
                raise ValueError('Unexpected encoding for byte prefix')
            chunks = []
            read = 0
            while read < MAX_BYTES:
                line = response.readline(MAX_BYTES - read)
                if not line:
                    break
                chunks.append(line)
                read += len(line)
                if re.match(rb'^gfc\s+90\s+90\s+', line) and line.endswith(b'\n'):
                    break
            data = b''.join(chunks)
            transfer.update(body_bytes_read=read, body_sha256=sha(data),
                            range_fallback='bounded streamed HTTP 200 prefix' if response.status == 200 else None)
        prefix = trim(data, 90)
        if not prefix.startswith(old):
            raise ValueError('Official source prefix differs from frozen model')
        parse_coefficients(prefix, 90)
        degree = 90
    except (OSError, ValueError) as error:
        transfer['degree90_failure'] = str(error)
        prefix = trim(old, 60)
        degree = 60
    prefix_coefficients, header = parse_coefficients(prefix, degree)
    old40, _ = parse_coefficients(old[:old.rfind(b'\n')+1], 40)
    if {k: v for k, v in prefix_coefficients.items() if k[0] <= 40} != old40:
        raise ValueError('Historical coefficients through 40 differ')
    path = RAW / f'EGM2008_DEG{degree}_PREFIX.gfc'
    with path.open('xb') as handle:
        handle.write(prefix)
    receipt = dict(transfer, file=str(path.relative_to(ROOT)), sha256=sha(prefix),
                   bytes_retained=len(prefix), degree=degree, coefficient_count=len(prefix_coefficients),
                   identical_through_40=True, header=header, full_model_downloaded=False,
                   degree_one='Absent in official source by geocentric convention, represented as zero')
    with (EX / 'gravity_source_receipt.json').open('x') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
