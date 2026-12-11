"""Freeze only GFZ drivers needed for the two registered V107 windows."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime,timedelta
import json
import hashlib
from urllib.parse import urlencode

from astropy.time import Time
from atmosphere.msis_density_provider import FrozenGfzDrivers
from audit_swarm_operational_sources_v107 import EX, RAW
from prepare_fourcastden_swarm_observation_v1 import bounded_get

def prepare():
    windows=json.loads((EX/"candidate_windows.json").read_bytes())
    times={day:datetime.fromisoformat(windows["screened"][day]["t0"]) for day in windows["selected"]}
    low=min(times.values()).date()
    high=max(times.values()).date()
    constraints={"Fobs":(low-timedelta(days=40),high+timedelta(days=40)),
                 "ap":(low-timedelta(days=3),high),"Ap":(low,high)}
    def fetch(index):
        a,b=constraints[index]
        query=dict(start=f"{a}T00:00:00Z",end=f"{b}T23:59:59Z",index=index)
        if index!="Fobs":
            query["status"]="def"
        url="https://kp.gfz.de/app/json/?"+urlencode(query)
        path=RAW/f"GFZ_{index}.json"
        if not path.exists():
            bounded_get(url,path,64*2**10)
        body=json.loads(path.read_bytes())
        times=body["datetime"]
        values=body[index]
        if len(times)!=len(values) or len(times)!=len(set(times)):
            raise ValueError("Invalid GFZ archive")
        status=body.get("Apstatus" if index=="Ap" else "status")
        if index!="Fobs" and (not isinstance(status,list) or len(status)!=len(values) or any(s!="def" for s in status)):
            raise ValueError("Missing definitive GFZ status")
        missing=[t for t,x in zip(times,values) if x is None or x<0]
        normalized={t if index=="ap" else t[:10]:x for t,x in zip(times,values) if t not in missing}
        return index,normalized,dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),url=url,rows=len(normalized),missing=missing,status="def" if index!="Fobs" else "observed")
    with ThreadPoolExecutor(max_workers=3) as pool:
        fetched=list(pool.map(fetch,constraints))
    data={k:v for k,v,_ in fetched}
    path=RAW/"frozen_gfz.json"
    with path.open("x") as handle:
        json.dump(dict(solar_observed_sfu=data["Fobs"],ap_3hour=data["ap"],Ap_daily=data["Ap"]),handle)
    provider=FrozenGfzDrivers(path)
    result=dict(status="CONDITIONAL_HINDCAST",sources={k:x for k,_,x in fetched},
                frozen_sha256=provider.sha256,drivers={})
    for key,epoch in times.items():
        try:
            result["drivers"][key]=asdict(provider.at(Time(epoch,scale="utc")))
        except ValueError as error:
            result["drivers"][key]=dict(status="DRIVER_GATE_FAILED",reason=str(error))
    result["initial_numeric_check"]="Initial raw-value check stopped on a GFZ missing-value sentinel. No model run and no replacement; adapted reporting records the blocked windows."

    with (EX/"frozen_driver_receipt.json").open("x") as handle:
        json.dump(result,handle,indent=2)
    print(result,flush=True)

if __name__=="__main__":
    prepare()
