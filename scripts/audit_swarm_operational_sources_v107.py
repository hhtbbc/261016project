"""Bounded ESA parent traversal and VirES metadata audit (no bulk orbit downloads)."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
TAG = "swarm_operational_initial_state_v107"
EX, RAW, RES = (ROOT / part / TAG for part in ("experiments", "data/raw", "results"))
BASE = "https://swarm-diss.eo.esa.int/?"
HAPI = "https://vires.services/hapi/"
START = "20231101"
LIMIT = 4 * 2**20

class Catalog:
    def __init__(self):
        self.receipts = {}

    def read(self, key, url):
        try:
            path = RAW / f"{key.replace('/', '_')}.json"
            if path.exists():
                raw = path.read_bytes()
                status = None
            else:
                with urlopen(url, timeout=18) as response:
                    raw = response.read(LIMIT + 1)
                    status = response.status
                if len(raw) > LIMIT:
                    raise ValueError("bounded metadata size exceeded")
                json.loads(raw)
                with path.open("xb") as handle:
                    handle.write(raw)
            data = json.loads(raw)
            self.receipts[key] = dict(url=url, http_status=status, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            return data
        except (OSError,ValueError) as error:
            self.receipts[key] = dict(url=url, error=str(error))
            return {}

    def children(self, folder, count=10000):
        url = BASE + urlencode(dict(do="list", maxfiles=count, pos=0, file=folder))
        result = self.read(folder,url)
        rows = result.get("results",[])
        self.receipts[folder].update(success=result.get("success"), returned=len(rows),
            pagination=result.get("more"), directories=[x["path"] for x in rows if x.get("is_dir")])
        return {x["name"]:x for x in rows}

    def descend(self, folder, *names):
        for name in names:
            row=self.children(folder).get(name)
            if not row or not row.get("is_dir"):
                return {}
            folder=row["path"]
        return self.children(folder)


def dates(rows, pattern):
    output={}
    for row in rows.values():
        match=re.fullmatch(pattern,row["name"])
        if match and match[1]>=START:
            output.setdefault(match[1], []).append(row)
    return output


def main():
    catalog=Catalog()
    roots=catalog.children("swarm")
    sources={}
    if "Fast" in roots:
        path=roots["Fast"]["path"]
        for family in ("GPSxNAV","MODx_SC"):
            sources["FAST_"+family]=catalog.descend(path,"Level1b",family,"Sat_A")
    if "Level1b" in roots:
        path=roots["Level1b"]["path"]
        for family in ("GPSxNAV","MODx_SC","SC_xDYN","STRxATT"):
            sources["OPER_"+family]=catalog.descend(path,"Latest_baselines",family,"Sat_A")
    if "Level2daily" in roots:
        sources["SP3COM"]=catalog.descend(roots["Level2daily"]["path"],"Latest_baselines","POD","RD","Sat_A")
    hapi=catalog.read("vires_catalog",HAPI+"catalog")
    ids=[x["id"] for x in hapi.get("catalog",[]) if any(s in x["id"] for s in ("GPSANAV","MODA_SC"))]
    vires={v:catalog.read("vires_"+v,HAPI+"info?"+urlencode(dict(id=v))) for v in ids if "FAST" in v}
    patterns=dict(FAST_GPSxNAV=r"SW_FAST_GPSANAV_1B_(\d{8})T.*\.ZIP",
                  FAST_MODx_SC=r"SW_FAST_MODA_SC_1B_(\d{8})T.*\.ZIP",
                  OPER_GPSxNAV=r"SW_OPER_GPSANAV_1B_(\d{8})T.*\.ZIP",
                  OPER_MODx_SC=r"SW_OPER_MODA_SC_1B_(\d{8})T.*\.ZIP",
                  OPER_SC_xDYN=r"SW_OPER_SC_ADYN_1B_(\d{8})T.*\.ZIP",
                  OPER_STRxATT=r"SW_OPER_STRAATT_1B_(\d{8})T.*\.ZIP")
    groups={k:dates(sources.get(k,{}),pattern) for k,pattern in patterns.items()}
    # Precise SP3 archives start at 23:59:42 UTC on the preceding day.
    from datetime import datetime,timedelta
    rd=dates(sources.get("SP3COM",{}),r"SW_OPER_SP3ACOM_2__(\d{8})T235942_\d{8}T235942_\d{4}\.ZIP")
    groups["SP3COM"]={(datetime.strptime(d,"%Y%m%d")+timedelta(days=1)).strftime("%Y%m%d"):r for d,r in rd.items()}
    common=(set(groups["FAST_GPSxNAV"])|set(groups["OPER_GPSxNAV"])|set(groups["FAST_MODx_SC"]))
    common &= set(groups["SP3COM"]) & set(groups["OPER_SC_xDYN"]) & set(groups["OPER_STRxATT"])
    selected={d:{k:groups[k][d] for k in groups if d in groups[k]} for d in sorted(common)[:3]}
    digest=dict(directories=catalog.receipts,vires=vires,vires_relevant_collection_ids=ids,
                date_counts={k:dict(days=len(v),first=min(v,default=None),last=max(v,default=None)) for k,v in groups.items()},
                listing_candidate_screen=selected)
    with (EX/"directory_audit.json").open("x") as handle:
        json.dump(digest,handle,indent=2)
    print(json.dumps({k:v for k,v in digest.items() if k!="directories"},indent=2),flush=True)


if __name__=="__main__":
    main()
