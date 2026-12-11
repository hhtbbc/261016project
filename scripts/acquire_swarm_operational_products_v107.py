"""Select the first complete FAST-directory overlaps and fetch only their files."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode
import zipfile

from audit_swarm_operational_sources_v107 import BASE, EX, RAW
from prepare_fourcastden_swarm_observation_v1 import bounded_get

STAMP = "%Y%m%dT%H%M%S"
CAP = 32 * 2**20


def directory(suffix):
    return json.loads((RAW / f"{suffix}.json").read_bytes())["results"]


def listing_stamp(row):
    return datetime.fromtimestamp(row["mtime"], timezone.utc).replace(tzinfo=None)


def select():
    prefix = "swarm_Fast_Level1b_"
    items = {}
    for key, family in (("GPSxNAV","GPSxNAV"),("FAST_MOD","MODx_SC")):
        pool = {}
        for row in directory(prefix+family+"_Sat_A"):
            found = re.search(r"_(\d{8}T\d{6})_(\d{8}T\d{6})_",row["name"])
            if not found:
                continue
            start, stop = [datetime.strptime(s,STAMP) for s in found.groups()]
            if stop-start < timedelta(hours=1):
                continue
            pool[start]=row,stop
        items[key]=pool
    paths={"SP3COM":"swarm_Level2daily_Latest_baselines_POD_RD_Sat_A",
          "SC_ADYN":"swarm_Level1b_Latest_baselines_SC_xDYN_Sat_A",
          "STRAATT":"swarm_Level1b_Latest_baselines_STRxATT_Sat_A"}
    overlap={}
    for kind,path in paths.items():
        pool={}
        for row in directory(path):
            stamp=re.findall(r"(\d{8}T\d{6})",row["name"])
            if len(stamp)!=2 or (kind=="SP3COM" and not row["name"].endswith("_0203.ZIP")):
                continue
            day=(stamp[1] if kind=="SP3COM" else stamp[0])[:8]
            pool[day]=row
        overlap[kind]=pool
    candidates={}
    for start in sorted(set(items["GPSxNAV"]) & set(items["FAST_MOD"])):
        pair={k:v[start] for k,v in items.items()}
        latest=max(max(listing_stamp(row),stop) for row,stop in pair.values())
        # Fixed rule, rounded up and aligned to the established SP3 UTC phase.
        t0=latest.replace(second=0,microsecond=0)+timedelta(minutes=1,seconds=2)
        day=t0.strftime("%Y%m%d")
        if (t0+timedelta(hours=6)).date()!=t0.date() or day in candidates:
            continue
        if any(day not in v for v in overlap.values()):
            continue
        ages={k:(t0-stop).total_seconds() for k,(_,stop) in pair.items()}
        if max(ages.values())>43200:
            continue
        candidates[day]=dict(t0=t0.isoformat(),t0_definition="mtime-based retrospective proxy, not publication",
            selected_assets={**{k:row for k,(row,_) in pair.items()},**{k:v[day] for k,v in overlap.items()}},
            nominal_age_s=ages)
        if len(candidates)==3:
            break
    return candidates


def fetch(label,row):
    file=RAW/row["name"]
    try:
        if file.name!=row["name"]:
            raise ValueError("Unexpected file name")
        url=BASE+urlencode(dict(do="download",file=row["path"]))
        info=bounded_get(url,file,row["size"],expected=row["size"])
        members={}
        with zipfile.ZipFile(file) as archive:
            if sum(x.file_size for x in archive.infolist())>64*2**20 or archive.testzip() is not None:
                raise ValueError("ZIP verification failed")
            for member in archive.infolist():
                name=Path(member.filename)
                ext=name.suffix.lower()
                if ext not in (".sp3",".hdr"):
                    continue
                if name.name!=member.filename or ext in members:
                    raise ValueError("Unsafe or duplicate ZIP member")
                raw=archive.read(member)
                with (RAW/member.filename).open("xb") as out:
                    out.write(raw)
                members[ext]=dict(name=member.filename,sha256=hashlib.sha256(raw).hexdigest(),
                                  crc32=f"{member.CRC:08x}",bytes=len(raw))
        return label,dict(url=url,bytes=info["bytes"],sha256=info["SHA256"],members=members,
                          mtime_UTC=listing_stamp(row).isoformat(),filename=row["name"])
    except (OSError,ValueError,zipfile.BadZipFile) as error:
        return label,dict(filename=row["name"],failure=str(error))


def main():
    candidates=select()
    trials=dict(list(candidates.items())[:2])
    tasks=[(f"{day}/{kind}",row) for day,data in trials.items() for kind,row in data["selected_assets"].items()
           if kind in ("GPSxNAV","FAST_MOD","SP3COM")]
    if sum(x["size"] for _,x in tasks)>CAP:
        raise ValueError("Archive budget exceeded")
    with (EX/"candidate_windows.json").open("x") as handle:
        json.dump(dict(screened=candidates,selected=list(trials),selection="earliest same-window FAST GPSxNAV/MOD pair with final SP3 and both auxiliaries, after the 2023 transition",
                       actual_publication_used=False,archive_budget_bytes=CAP),handle,indent=2)
    with ThreadPoolExecutor(max_workers=3) as workers:
        receipts=dict(workers.map(lambda p:fetch(*p),tasks))
    with (EX/"product_acquisition.json").open("x") as handle:
        json.dump(receipts,handle,indent=2)
    print({k:list(v.get("members",{})) or v.get("failure") for k,v in receipts.items()},flush=True)


if __name__=="__main__":
    main()
