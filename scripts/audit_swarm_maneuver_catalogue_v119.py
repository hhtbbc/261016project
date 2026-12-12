"""Inspect advertised official catalogue branches without guessing product URLs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
TAG = 'swarm_maneuver_external_evidence_v119'
EX, RAW = ROOT/'experiments'/TAG, ROOT/'data/raw'/TAG
V118 = ROOT/'experiments/swarm_maneuver_evidence_v118'
R118 = ROOT/'data/raw/swarm_maneuver_evidence_v118'
R107 = ROOT/'data/raw/swarm_operational_initial_state_v107'
TARGET = 'SW_OPER_AUXAORBMAN_20140115T115151_20260731T060336_0732'
DISS = 'https://swarm-diss.eo.esa.int/?'
MAX_BRANCHES = 72
RELEVANT = re.compile(r'^(Fast|Advanced|Multimission|Level1b|Level2daily|Level2longterm|'
                      r'Entire_mission_data|Latest_baselines|Sat_A|Swarm.*)$|POD|aux|orbit|orbman|manoeuv|'
                      r'maneuv|GPSxNAV|MODx_SC|STRxATT|SC_xDYN|ORBCNT', re.I)
REFS = {
    'esa_documents': 'https://www.esa.int/articles/about-us/directorates/earth-observation-programmes/futureeo/swarm/documents-and-publications',
    'eo_support': 'https://www.esa.int/About_Us/ESRIN/User_services_and_br_EO_Help_Desk',
    'eo_user_portal': 'https://myuserportal.eo.esa.int/',
    'esa_cpf_provider': 'https://edc.dgfi.tum.de/en/provider/ESA/v2/',
    'esa_operations': 'https://esoc.esa.int/content/swarm',
    'cpf_format': 'https://ilrs.gsfc.nasa.gov/data_and_products/formats/cpf.html',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, item):
    if path.resolve() != path or not path.is_relative_to(ROOT):
        raise ValueError('Expected non-symlink, project-local output')
    with path.open('x') as stream:
        json.dump(item, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def now():
    return datetime.now(timezone.utc).isoformat()


def fetch(url, file, maximum=4*2**20):
    if file.resolve()!=file or not file.is_relative_to(RAW) or file.exists():
        raise ValueError('Retrieval needs a new project-local path')
    started = now()
    receipt = dict(url=url, request_utc=started, reused=False)
    try:
        with urlopen(url, timeout=25) as r:
            receipt.update(http_status=r.status, final_url=r.url, media_type=r.headers.get_content_type())
            payload = r.read(maximum+1)
        if len(payload)>maximum:
            raise ValueError('Reply exceeds retrieval limit')
        with file.open('xb') as out:
            out.write(payload)
        receipt.update(bytes=len(payload), SHA256=sha(file), raw_path=str(file.relative_to(ROOT)), received_utc=now())
        return payload, receipt
    except (OSError, ValueError) as exc:
        receipt.update(http_status=receipt.get('http_status',getattr(exc,'code',None)), error=str(exc))
        return None, receipt


def target_match(name):
    return name == TARGET or name.startswith(TARGET+'.')


def directory(path, reused):
    url=DISS+urlencode(dict(do='list', file=path, maxfiles=10000, pos=0))
    if path in reused:
        local, source = reused[path]
        blob=local.read_bytes()
        verification = source is not None
        if verification and (sha(local) != source.get('SHA256') or local.stat().st_size != source.get('bytes')):
            raise ValueError('Inherited V118 catalogue checksum changed')
        item = dict(url=source['url'] if verification else url,
                    http_status=source.get('http_status') if verification else None,
                    SHA256=sha(local), bytes=len(blob), raw_path=str(local.relative_to(ROOT)), reused=True,
                    historical_checksum_verified=verification)
    else:
        blob,item=fetch(url,RAW/('diss_'+path.replace('/','_')+'.json'))
    if blob is None:
        return [],dict(item,status='QUERY_FAILED',path=path)
    try:
        doc=json.loads(blob)
        if doc.get('success') is not True or not isinstance(doc.get('results'),list):
            return [],dict(item,status='LIST_REJECTED',path=path)
        rows=doc['results']
        if any(row.get('path')!=path+'/'+row.get('name','') or not row.get('name') for row in rows):
            raise ValueError('Unexpected directory member path')
        target=[row for row in rows if not row.get('is_dir') and target_match(row['name'])]
        children=[row for row in rows if row.get('is_dir')]
        return children,dict(item,status='MATCH_LISTED' if target else 'PARTIAL_LIST' if doc.get('more') else 'NOT_LISTED',
                             path=path, children=[row['path'] for row in children], entries=len(rows),
                             exact_matches=target, pagination=bool(doc.get('more')))
    except (TypeError, ValueError) as exc:
        return [],dict(item,status='QUERY_FAILED',path=path,error=str(exc))


def catalogue():
    previous=json.loads((V118/'acquisition.json').read_text())
    reused={rec['entries'][0].rsplit('/',1)[0]:(R118/(key+'.json'),rec)
            for key,rec in previous['AUXAORBMAN']['DISS'].items() if rec['entries']}
    for p in R107.glob('swarm_*.json'):
        j=json.loads(p.read_text())
        rows=j.get('results',[])
        if rows and 'path' in rows[0]:
            folder=rows[0]['path'].rsplit('/',1)[0]
            reused.setdefault(folder,(p,None))
    seen=[]
    queue=['swarm']
    while queue and len(seen)<MAX_BRANCHES:
        batch=queue[:MAX_BRANCHES-len(seen)]
        queue=queue[len(batch):]
        with ThreadPoolExecutor(7) as workers:
            for children, receipt in workers.map(lambda path:directory(path,reused),batch):
                seen.append(receipt)
                for node in children:
                    name=node['name']
                    if RELEVANT.search(name) and not re.match(r'Sat_[BC]$',name,re.I):
                        queue.append(node['path'])
    dump(EX/'diss_catalogue.json',dict(target=TARGET, queried=seen, unvisited_matching_branches=queue,
                                     scope='Advertised relevant public branches only; no private/guessed paths'))
    matches=[x for rec in seen for x in rec.get('exact_matches',[])]
    for entry in matches:
        if entry.get('is_readable') and 0<entry.get('size',0)<30*2**20:
            data,rec=fetch(DISS+urlencode(dict(do='download',file=entry['path'])),entry['name'],entry['size'])
            dump(EX/'aux_download.json',dict(catalogue_record=entry, acquisition=rec,
                  identity_status='AWAITING_NATIVE_METADATA' if data and len(data)==entry['size'] else 'UNVERIFIED'))
            break
    native=previous['AUXAORBMAN']['native_STAC']
    path=ROOT/native['raw_path']
    if sha(path)!=native['SHA256']:
        raise ValueError('Inherited STAC source checksum changed')
    registry=json.loads(path.read_text())
    links=[l for l in registry['links'] if l.get('rel')=='child' and re.search(
        r'SP3|ORBMAN|ORBCNT|GPSxNAV|MODx.SC|SC.xDYN|STRxATT',l.get('href',''),re.I)]
    catalogs=[]
    for l in links:
        url=l['href']
        if urlparse(url).hostname!='ds.highway.esa.int':
            raise ValueError('Unexpected STAC host')
        label=url.rsplit('/',1)[-1]
        existing={ 'SW_SP3xKIN_2_':'stac_kin_collection.json','SW_SP3xCOM_2_':'stac_com_collection.json'}.get(label)
        if existing:
            meta=json.loads((V118/'official_reference_queries.json').read_text())
            receipt=meta['KIN' if 'KIN' in label else 'COM']
            p=R118/existing
            if sha(p)!=receipt['SHA256']:
                raise ValueError('Inherited STAC collection identity changed')
            blob=p.read_bytes()
            rc=dict(receipt,reused=True)
        else:
            blob,rc=fetch(url,RAW/('stac_'+label+'.json'))
        doc=json.loads(blob) if blob else {}
        catalogs.append(dict(rc, collection_id=doc.get('id'), title=doc.get('title'),
                             status='METADATA_ONLY' if doc else 'QUERY_FAILED'))
    dump(EX/'stac_catalogue.json',dict(native_SHA256=native['SHA256'], native_http_status=native['http_status'],
          native_url=native['url'], matching_collections=catalogs,
          AUX_collection_links=[l for l in links if 'ORBMAN' in l['href'].upper()],
          status='REGISTRY_ADVERTISES_NO_ORBMAN_COLLECTION' if not any('ORBMAN' in x['href'].upper() for x in links)
          else 'ORBMAN_COLLECTION_REQUIRES_EXACT_ITEM_CHECK'))
    with ThreadPoolExecutor(6) as w:
        queries={k:r for k,r in w.map(lambda item:(item[0],fetch(item[1],RAW/(item[0]+'.html'),2*2**20)[1]),REFS.items())}
    dump(EX/'official_source_queries.json',queries)


if __name__=='__main__':
    catalogue()
