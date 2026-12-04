"""Independently verify V94 artifacts and report which gates were reached."""
import csv
import json
from pathlib import Path
import zlib

from audit_multidate_v93 import digest, load
from run_end_to_end_orbit_v94 import EX, RAW, ROOT, NAMES, LIMIT, TAG, dump


def verify_ranges(receipt):
    requests = receipt['requests']
    assert sum(x['requested_bytes']+1 for x in requests)==receipt['reserved_bytes']<=LIMIT
    assert sum(x['body_bytes_read'] for x in requests)==receipt['bytes_read']
    for request in requests:
        if request['body_bytes_read']:
            assert request['status']==206
            assert request['Content-Range']==f"bytes {request['start']}-{request['end']}/18149758909"
            assert request['body_bytes_read']==request['requested_bytes']


def main():
    receipt = load(EX/'range_receipt.json')
    stage = load(EX/'stage_receipt.json')
    verify_ranges(receipt)
    offsets = {x['name']:x for x in load(EX/'member_offsets.json')} if (EX/'member_offsets.json').exists() else {}
    passed = {x['file']:x for x in receipt['passed']}
    rows=[]
    for name in NAMES:
        item = offsets.get(name,{})
        if name in passed:
            path = RAW/name
            assert path.stat().st_size==item['bytes']
            assert f'{zlib.crc32(path.read_bytes()):08x}'==item['crc32']
            assert digest(path)==passed[name]['sha256']
            assert len(passed[name]['stats'])==14
        rows.append(dict(file=name,status='PASS' if name in passed else 'NOT_ACCEPTED',
                         offset=item.get('offset'),compressed_bytes=item.get('compressed'),
                         uncompressed_bytes=item.get('bytes'),CRC32=item.get('crc32'),
                         SHA256=passed.get(name,{}).get('sha256')))
    out=ROOT/'results'/TAG
    assert out.resolve()==out
    with (out/'author_hourly_acceptance.csv').open('x',newline='') as file:
        writer=csv.DictWriter(file, fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    dump('independent_verification.json',dict(asset_bytes_and_crc_verified=len(passed),
         range_budget_verified=True,stage=stage['status'],accepted_members=len(passed),
         new_forwards=stage['new_forwards'],orbit_groups_completed=stage['propagations'],
         valid_historical_pairs=None,calibration_parameters=None,
         V94_density_metrics=None,V94_orbit_metrics=None))
    print(json.dumps(dict(accepted=len(passed),stage=stage['status'])))


if __name__=='__main__':
    main()
