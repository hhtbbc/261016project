"""One bounded prospective intake; raw evidence is local and never overwritten."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import ctypes
import hashlib
import json
from pathlib import Path
import re
import resource
import socket
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TAG = "swarm_operational_initial_state_v108"
EX, RAW, RES = (ROOT / base / TAG for base in ("experiments","data/raw","results"))
ESA_HOST = "swarm-diss.eo.esa.int"
ESA = f"https://{ESA_HOST}/?"
KiB = 1024
MiB = 1024 * KiB


def now():
    return datetime.now(timezone.utc).isoformat()


def dump(path, obj):
    if path.resolve()!=path or not path.is_relative_to(ROOT):
        raise ValueError("Output is outside the project")
    with path.open("x") as f:
        json.dump(obj,f,indent=2,allow_nan=False)
        f.write("\n")


def publish_http_receipt(path, receipt):
    """Keep exact raw HTTP headers local and publish only timing/integrity fields."""
    allowed={"date","last-modified","etag","content-length","content-type","age","cache-control",
             "content-range","transfer-encoding","content-disposition","expires"}
    def clean(value):
        if isinstance(value,dict):
            return {k:( [item for item in v if item[0].lower() in allowed] if k=="response_headers"
                        else clean(v)) for k,v in value.items()}
        if isinstance(value,list):
            return [clean(item) for item in value]
        return value
    original=RAW/(path.stem+"_raw_http.json")
    dump(original,receipt)
    public=clean(receipt)
    public["raw_header_receipt_SHA256"]=hashlib.sha256(original.read_bytes()).hexdigest()
    dump(path,public)


def clock_status():
    # Linux adjtimex with modes=0 only queries the kernel, it changes no settings.
    try:
        call=ctypes.CDLL(None,use_errno=True).adjtimex
        storage=(ctypes.c_long*64)()
        state=call(ctypes.byref(storage))
        return dict(utc=now(),clock="CLOCK_REALTIME",kernel_adjtimex_state=state,
            ntp_kernel_state={0:"TIME_OK",5:"TIME_ERROR"}.get(state,"UNVERIFIED"),
            independent_traceable_uncertainty_s=None,hostname_sha256=hashlib.sha256(socket.gethostname().encode()).hexdigest())
    except (OSError,AttributeError):
        return dict(utc=now(),clock="CLOCK_REALTIME",ntp_kernel_state="UNVERIFIED",independent_traceable_uncertainty_s=None)


def receive(key, url, cap, expected=None):
    path=RAW/key
    if path.resolve()!=path or path.exists() or not path.is_relative_to(RAW):
        raise ValueError("Existing or unsafe intake path")
    begin=now()
    tick=time.monotonic()
    receipt=dict(url=url,request_start_UTC=begin,received_complete_UTC=None,formal_publication_UTC=None)
    try:
        request=Request(url,headers={"Accept-Encoding":"identity","Cache-Control":"no-cache"})
        with urlopen(request,timeout=30) as response:
            receipt.update(http_status=response.status,final_url=response.geturl(),
                           response_headers=list(response.headers.raw_items()))
            if urlsplit(response.geturl()).hostname!=urlsplit(url).hostname:
                raise ValueError("Unexpected cross-host redirect")
            declared=response.headers.get("Content-Length")
            if response.status!=200 or (declared is not None and int(declared)>cap):
                raise ValueError("HTTP status or declared size outside contract")
            digest=hashlib.sha256()
            size=0
            with path.open("xb") as file:
                while True:
                    chunk=response.read(min(65536,cap-size+1))
                    if not chunk:
                        break
                    if size+len(chunk)>cap:
                        raise ValueError("Intake byte cap exceeded")
                    file.write(chunk)
                    digest.update(chunk)
                    size+=len(chunk)
            if (expected is not None and size!=expected) or (declared is not None and size!=int(declared)):
                raise ValueError("Intake size differs")
            receipt.update(received_complete_UTC=now(),sha256=digest.hexdigest(),bytes=size,file=key)
    except (ValueError,OSError) as error:
        receipt["error"]=str(error)
    receipt["elapsed_s"]=time.monotonic()-tick
    if path.is_file() and "sha256" not in receipt:
        receipt.update(partial_file=key,partial_bytes=path.stat().st_size,partial_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    return receipt


def main():
    started=time.monotonic()
    clock_before=clock_status()
    catalogs={}
    cache={}
    def list_folder(folder):
        if folder in cache:
            return cache[folder]
        ident=folder.replace("/","_")
        url=ESA+urlencode(dict(do="list",maxfiles=10000,pos=0,file=folder))
        rec=receive("listing_"+ident+".json",url,4*MiB)
        catalogs[folder]=rec
        if rec.get("received_complete_UTC"):
            body=json.loads((RAW/rec["file"]).read_bytes())
            rows={x["name"]:x for x in body.get("results",[])}
            rec.update(success=body.get("success"),returned=len(rows),pagination=body.get("more"),
                       directory_names=[k for k,x in rows.items() if x["is_dir"]])
        else:
            rows={}
        cache[folder]=rows
        return rows
    def follow(*parts):
        folder="swarm"
        for part in parts:
            row=list_folder(folder).get(part)
            if not row or not row["is_dir"]:
                return {}
            folder=row["path"]
        return list_folder(folder)
    families={}
    for label,branch in [
            ("GPSxNAV",("Fast","Level1b","GPSxNAV","Sat_A")),
            ("FAST_MOD",("Fast","Level1b","MODx_SC","Sat_A")),
            ("OPER_MOD",("Level1b","Latest_baselines","MODx_SC","Sat_A")),
            ("SP3COM",("Level2daily","Latest_baselines","POD","RD","Sat_A"))]:
        rows=follow(*branch)
        files=[v for v in rows.values() if not v["is_dir"] and v["name"].endswith(".ZIP")]
        families[label]=sorted(files,key=lambda x:x["name"])
    tail={k:v[-2:] for k,v in families.items()}
    pattern=re.compile(r"_(\d{8}T\d{6})_(\d{8}T\d{6})_(\d{4})\.ZIP$")
    def cut(row):
        return pattern.search(row["name"])
    overlaps={key:{cut(r)[1]:r for r in families[key] if cut(r)} for key in ("GPSxNAV","FAST_MOD")}
    common=sorted(set(overlaps["GPSxNAV"]) & set(overlaps["FAST_MOD"]))
    chosen={}
    if common:
        chosen={key:rows[common[-1]] for key,rows in overlaps.items()}
    previous=ROOT/"experiments/swarm_operational_initial_state_v107/product_acquisition.json"
    archived={x.get("filename") for x in json.loads(previous.read_text()).values() if x.get("sha256")}
    eligible={}
    for label,row in chosen.items():
        if row["name"] in archived or row["size"]>12*MiB:
            continue
        if Path(row["name"]).name!=row["name"]:
            raise ValueError("Unsafe ESA member filename")
        eligible[label]=row
    def acquire(item):
        label,row=item
        result=receive(row["name"],ESA+urlencode(dict(do="download",file=row["path"])),12*MiB,row["size"])
        result.update(product=label,listed_name=row["name"],directory_mtime_unix=row["mtime"])
        return label,result
    with ThreadPoolExecutor(max_workers=2) as pool:
        bodies=dict(pool.map(acquire,eligible.items()))
    publish_http_receipt(EX/"fast_directory_audit.json",dict(catalogs=catalogs,latest=tail,selected=chosen,
        selected_rule="latest common native start across ESA FAST NAV and MOD, no readiness inference from file times",
        evaluation_search="current final archive only; no new final SP3 downloaded"))
    publish_http_receipt(EX/"actual_reception_receipt.json",dict(clock_before=clock_before,clock_after=clock_status(),
        assets=bodies,wall_s=time.monotonic()-started,peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    print({k:{p:v.get(p) for p in ("listed_name","received_complete_UTC","bytes","error")} for k,v in bodies.items()},flush=True)


if __name__=="__main__":
    main()
