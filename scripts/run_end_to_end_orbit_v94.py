"""V94 asset acquisition and prerequisite checks for the fixed Mar 23 arc."""
import argparse
import json
from pathlib import Path
import resource
import time
import zipfile
import zlib

import numpy as np
from astropy.time import Time, TimeDelta

from audit_multidate_v93 import digest, read, load, candidate, tle_inventory
from fourcastden.multidate import BoundedRemoteZip, validate_npz
from orbit.frames import configure_time_data

ROOT = Path(__file__).resolve().parents[1]
TAG = 'end_to_end_orbit_prediction_v94'
EX, RAW = (ROOT / parent / TAG for parent in ('experiments','data/raw'))
DAY = '2023-03-23'
NAMES = tuple(f'2023_03_23_{hour:02d}0000.npz' for hour in range(4,14))
LIMIT = 32*2**20
PRIOR = ROOT/'experiments/multidate_window_preregistration_v93'
PREFIX = ROOT/'experiments/fourcastden_four_model_multidate_v1'
APPROVED = {
    'models/checkpoints/author/Direct_ckpt.tar':'212187479c2df3ead151ec339683198f9e0632e23b892ac4d829ce1048724efb',
    'experiments/fourcastden_four_model_multidate_v1/Direct.yaml':'6c7d18b7b3604ff88b982095d6a6109bc76e5f8662bcb55f6862efe2095c1978',
    'data/processed/fourcastden_four_model_multidate_v1/2023-03-23_Direct.npz':'049c9ffbb4156f25f69c200282134bcf9d5496be661e0d9da08ba1450f0999d7',
    'data/raw/fourcastden_four_model_multidate_v1/2023_03_23_030000.npz':'39509750dacb5e2e25e3f8d2239fd4df5f06e448624b5c28618fd83c9bbfd51a',
    'configs/provisional_common_force_model.json':'4c8c1a5b85bfc50b8cc8ced8f85e55154fda696a495c5972ecb08241854778f8',
}


def dump(name,data):
    with (EX/name).open('x') as handle:
        json.dump(data,handle,indent=2,ensure_ascii=False,allow_nan=False)
        handle.write('\n')


def verify_inputs():
    configure_time_data()
    frozen = next(row for row in read(PRIOR/'candidate_windows.csv') if row['date']==DAY)
    row, details = candidate(DAY,tle_inventory())
    for key in ('SP3_SHA256','HDR_SHA256','DNSAPOD_SHA256','GFZ_SHA256','start_UTC','end_UTC'):
        if row[key]!=frozen[key]:
            raise ValueError(f'Candidate differs from preregistration: {key}')
    # The user-given directory omits this date. Use the identical SHA-bound V93 asset.
    for path,wanted in APPROVED.items():
        if digest(ROOT/path)!=wanted:
            raise ValueError(f'Identity mismatch: {path}')
    for item in details['author_frame_inventory']:
        item['physical_checks']=validate_npz(ROOT/item['path'])
    from atmosphere.msis_density_provider import FrozenGfzDrivers
    drivers = FrozenGfzDrivers(ROOT/'configs/nrlmsis2023_gfz_frozen.json')
    drivers.at(Time(row['start_UTC'],scale='utc')+TimeDelta(21600,format='sec'))
    prefix = ROOT/'data/processed/fourcastden_four_model_multidate_v1/2023-03-23_Direct.npz'
    with np.load(prefix,allow_pickle=False) as data:
        pred = data['pred']
        if pred.shape!=(1,3,171,36,72) or not np.isfinite(pred).all():
            raise ValueError('Saved prefix contract failed')
        # Use normalized predictions as-is, including the saved 03 UTC state.
        from fourcastden.logden import decode_physical
        den = decode_physical(pred[0],data['means'][:171],data['stds'][:171],False)[:,142:]
        if not np.isfinite(den).all() or not (den>0).all():
            raise ValueError('Saved prefix DEN failed')
        prior = load(PREFIX/f'{DAY}_Direct_runtime.json')
        if prior['formal_forwards']!=2 or prior['result_sha256']!=APPROVED[str(prefix.relative_to(ROOT))]:
            raise ValueError('Saved prefix receipt failed')
    dump('input_identity.json',dict(candidate=row,details=details,verified=APPROVED,prefix_shape=list(pred.shape),
        prefix_physical_DEN_positive=True,candidate_density_values_read=0))


def match_member(info, frozen):
    if (info.filename,info.file_size,info.compress_size,info.CRC,info.compress_type)!=(
            frozen['name'],frozen['bytes'],frozen['compressed'],frozen['crc'],frozen['method']):
        raise ValueError(f'Stored central directory differs: {info.filename}')


def fetch():
    inventory_path = ROOT/'logs/test_archive_inventory.json'
    inventory = {entry['name']:entry for entry in load(inventory_path)}
    archive = load(ROOT/'logs/zenodo_21859635_20261019.json')['files'][0]
    if archive['key']!='2023.zip' or archive['size']!=18149758909:
        raise ValueError('Archive identity mismatch')
    plan = [inventory[name] for name in NAMES]
    dump('fetch_once.json',dict(archive=archive['key'],archive_bytes=archive['size'],limit_bytes=LIMIT,
         inventory_sha256=digest(inventory_path),members=plan))
    remote = BoundedRemoteZip(archive['links']['self'],archive['size'],limit=LIMIT)
    completed = []
    failure = None
    try:
        with zipfile.ZipFile(remote) as zip_remote:
            members = [zip_remote.getinfo(name) for name in NAMES]
            for member,expected in zip(members,plan):
                match_member(member,expected)
            dump('member_offsets.json',[dict(name=x.filename,offset=x.header_offset,compressed=x.compress_size,
                                             bytes=x.file_size,crc32=f'{x.CRC:08x}') for x in members])
            for member in members:
                body = zip_remote.read(member)
                if zlib.crc32(body)!=member.CRC:
                    raise ValueError(f'CRC mismatch: {member.filename}')
                path = RAW/member.filename
                with path.open('xb') as handle:
                    handle.write(body)
                stats = validate_npz(path)
                path.chmod(0o444)
                completed.append(dict(file=member.filename,sha256=digest(path),stats=stats))
                print(f'PASS {member.filename}',flush=True)
    except Exception as error:
        failure = dict(type=type(error).__name__,http_status=getattr(error,'code',None),message=str(error))
    finally:
        dump('range_receipt.json',dict(bytes_read=remote.total,reserved_bytes=remote.reserved,
            limit_bytes=LIMIT,requests=remote.requests,passed=completed,failure=failure,
            archive_URL=archive['links']['self']))
    return failure is None and len(completed)==10


def gpu_probe():
    import torch
    return dict(torch_version=torch.__version__,compiled_cuda=torch.version.cuda,
                device_nodes=[p.name for p in sorted(Path('/dev').glob('nvidia*'))],
                cuda_available=torch.cuda.is_available(),cuda_device_count=torch.cuda.device_count())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--acquire',action='store_true',required=True)
    parser.parse_args()
    started=time.perf_counter()
    for path in (EX,RAW):
        if path.resolve()!=path or not path.is_dir():
            raise ValueError('Require a fresh directory in the project')
    dump('execution_once.json',dict(date=DAY,window_s=21600,commit='96e38556dd67b02a0a1d5811d12edc25b3ce1081',
        no_retry=True,protocol_sha256=digest(PRIOR/'protocol_freeze.json')))
    probe=gpu_probe()
    dump('gpu_probe.json',probe)
    ok=False
    status='BLOCKED_INPUT_IDENTITY'
    try:
        verify_inputs()
        status='BLOCKED_AUTHOR_RANGE'
        ok=fetch()
        if ok:
            status='BLOCKED_GPU_UNAVAILABLE' if not probe['cuda_available'] else 'ASSETS_ACCEPTED_GPU_PRESENT'
    finally:
        dump('stage_receipt.json',dict(status=status,all_ten_fields_accepted=ok,
            cuda_available=probe['cuda_available'],new_forwards=0,propagations=0,calibrations=0,
            observation_density_reads=0,wall_s=time.perf_counter()-started,
            peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
        print(status,flush=True)


if __name__=='__main__':
    main()
