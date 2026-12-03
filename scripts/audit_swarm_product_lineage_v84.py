"""Audit catalogue listings and the installed 2023 COM headers; never fetch a product."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments/thermosphere_swarm_product_independence_v84"
BASE = "swarm/Level2daily/Latest_baselines"
DAYS = ("20210621", "20220621")
ORBIT_DAYS = ("20230321", "20230322", "20230323", "20230104", "20230324")
DIRS = {"DNSAACC":"DNS/ACC", "TDAAVAL":"DNS/ACC_VAL", "DNSAPOD":"DNS/POD",
        "DNSAVAL":"DNS/POD_VAL", "SP3ACOM":"POD/RD", "SP3AVAL":"POD/VAL"}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(name, obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n")

def table(name, rows):
    with (OUT/name).open("w",newline="") as f:
        w=csv.DictWriter(f,rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def product_day(name, is_orbit):
    stamps=re.findall(r"(\d{8})T\d{6}",name)
    if len(stamps)!=2:
        return ""
    return stamps[1 if is_orbit else 0]

def catalogue(item):
    family,folder=item
    orbit=family.startswith("SP3")
    days=sorted((*DAYS,*ORBIT_DAYS) if orbit else DAYS)
    folder=f"{BASE}/{folder}/Sat_A"
    pos=0
    count=0
    receipts=[]
    hits={day:[] for day in days}
    first=last=None
    complete=False
    for _ in range(16):
        url="https://swarm-diss.eo.esa.int/?"+urlencode({"do":"list","maxfiles":700,"pos":pos,"file":folder})
        b=subprocess.check_output(["curl","-fsSL","--max-time","15","--max-filesize","420000",url])
        doc=json.loads(b)
        assert doc["success"] is True
        allrows=next(v for v in doc.values() if isinstance(v,list))
        if not allrows:
            complete=True
            break
        ds=[product_day(r["name"],orbit) for r in allrows]
        assert all(ds) and all(a<=b for a,b in zip(ds,ds[1:]))
        assert last is None or last<=ds[0]
        first=first or ds[0]
        last=ds[-1]
        receipts.append(dict(url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),
                             start=ds[0],end=ds[-1],entries=len(allrows)))
        count+=len(allrows)
        for day,r in zip(ds,allrows):
            if day in hits:
                hits[day].append(dict(name=r["name"],bytes=r["size"],path=r["path"]))
        pos+=len(allrows)
        if max(days)<last or len(allrows)<700:
            complete=True
            break
    assert complete
    return family,dict(folder=folder,scanned=count,first_day=first,last_day=last,receipts=receipts,exact_days=hits)

def local_com():
    sources=[ROOT/x for x in ("data/raw/orbits/swarm_a/extracted","data/raw/swarm_coordinate_orbit_readiness_v1/extracted")]
    anchors={}
    for src in ("experiments/common_density_h6_v1/protected.json",
                "experiments/swarm_coordinate_orbit_readiness_v1/protected.json"):
        anchors.update(json.loads((ROOT/src).read_text()))
    result=[]
    for source in sources:
        for sp3 in sorted(source.glob("*SP3ACOM*0203.sp3")):
            assert sp3.resolve()==sp3
            hdr=sp3.with_suffix(".HDR")
            fixed=ET.parse(hdr).find("Fixed_Header")
            assert fixed.findtext("File_Version")=="0203" and fixed.findtext("Mission")=="Swarm"
            digest=sha(sp3)
            assert digest==anchors[str(sp3.relative_to(ROOT))]
            p=v=epoch=0
            with sp3.open(encoding="ascii") as f:
                header=[next(f).rstrip() for _ in range(22)]
                for line in f:
                    epoch+=line.startswith("*")
                    p+=line.startswith("PL47")
                    v+=line.startswith("VL47")
            assert header[0].startswith("#dV") and header[0][46:51]=="IGS20"
            assert "GPS" in header[12].split() and "L47" in header[2]
            assert epoch==p==v==8640
            result.append(dict(file=sp3.name,source=str(sp3.relative_to(ROOT)),SHA256=digest,
              HDR_SHA256=sha(hdr),SP3="d/V",frame="IGS20",time_system="GPS",id="L47",
              P_records=p,V_records=v,interval_s=float(header[1].split()[3]),
              GPS_first=" ".join(header[0].split()[:6])[3:],
              family_reference_point="CoM",local_validation_report=False,
              status="HEADER_AND_PIN_PASS_DAY_SPECIFIC_VAL_NOT_LOCAL"))
    assert len(result)==5
    return result

def main():
    assert OUT.resolve()==OUT
    with ThreadPoolExecutor(4) as pool:
        results=dict(pool.map(catalogue,DIRS.items()))
    save("official_catalogue_receipts.json",results)
    table("sp3com_2023_header_audit.csv",local_com())

if __name__=="__main__":
    main()
