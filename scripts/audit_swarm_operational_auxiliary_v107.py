"""Audit unmodified SC_ADYN/STRAATT records and version evidence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
import zipfile

import numpy as np
from audit_swarm_operational_sources_v107 import BASE,EX,RAW,ROOT
from prepare_fourcastden_swarm_observation_v1 import bounded_get

def sha(data):
    return hashlib.sha256(data).hexdigest()

def current_evidence(day,kind,row,t0):
    try:
        url=BASE+urlencode(dict(do="download",file=row["path"]))
        archive=RAW/row["name"]
        receipt=bounded_get(url,archive,row["size"],expected=row["size"])
        with zipfile.ZipFile(archive) as package:
            members=package.infolist()
            if sum(m.file_size for m in members)>18*2**20 or package.testzip() is not None:
                raise ValueError("Bad bounded CDF ZIP")
            cdf,= [m for m in members if m.filename.endswith(".cdf")]
            if Path(cdf.filename).name!=cdf.filename:
                raise ValueError("Unsafe archive member")
            path=RAW/cdf.filename
            raw=package.read(cdf)
            with path.open("xb") as handle:
                handle.write(raw)
        import cdflib
        from orbit.swarm_force_inputs import cdf_epoch_utc64
        with cdflib.CDF(path) as data:
            attrs=data.globalattsget()
            if attrs["File_Version"]!=["0602"] or data.varinq("Timestamp").Data_Type_Description!="CDF_EPOCH":
                raise ValueError("Unexpected CDF identity")
            timestamps=cdf_epoch_utc64(data.varget("Timestamp"))
            stop=datetime.fromisoformat(t0)+timedelta(hours=6)
            first,last=np.searchsorted(timestamps,np.array([t0,stop.isoformat()],dtype="datetime64[ns]"))
            sl=dict(startrec=int(first),endrec=int(last-1))
            if last-first!=21600:
                raise ValueError("Expected 21600 native timestamps in the window")
            content=dict(rows=int(last-first),first_UTC=str(timestamps[first]),last_UTC=str(timestamps[last-1]),
                         global_input_evidence={k:v for k,v in attrs.items() if "input" in k.lower() or "ref_doc" in k.lower()})
            if kind=="SC_ADYN":
                if data.varattsget("m_SC")["UNITS"]!="kg":
                    raise ValueError("Mass unit mismatch")
                mass=data.varget("m_SC",**sl)
                dt=data.varget("dt_thr",**sl)
                f=data.varget("f_thr",**sl)
                if not np.isfinite(mass).all() or (mass<=0).any():
                    raise ValueError("Invalid mass block")
                content.update(mass_range_kg=[float(mass.min()),float(mass.max())],
                               nonzero_dt_thr_rows=int(np.count_nonzero(np.any(dt>0,axis=1))),
                               nonzero_nominal_f_thr_rows=int(np.count_nonzero(np.any(f!=0,axis=1))))
            else:
                q=data.varget("q",**sl)
                codes,counts=np.unique(data.varget("Maneuver_Id",**sl),return_counts=True)
                content.update(finite_q_rows=int(np.isfinite(q).all(axis=1).sum()),
                               maneuver_raw=dict(zip(map(str,codes.tolist()),map(int,counts))))
        return f"{day}/{kind}",dict(zip_sha256=receipt["SHA256"],filename=row["name"],url=url,
            cdf_SHA256=sha(raw),version="0602",**content)
    except (OSError,ValueError,KeyError,RuntimeError,zipfile.BadZipFile) as error:
        return f"{day}/{kind}",dict(failure=str(error),filename=row["name"])

def main():
    windows=json.loads((EX/"candidate_windows.json").read_bytes())
    tasks=[(day,k,row,windows["screened"][day]["t0"])
           for day in windows["selected"]
           for k,row in windows["screened"][day]["selected_assets"].items() if k in ("SC_ADYN","STRAATT")]
    if sum(row["size"] for _,_,row,_ in tasks)>16*2**20:
        raise ValueError("Auxiliary budget exceeded")
    with ThreadPoolExecutor(max_workers=2) as pool:
        fetched=dict(pool.map(lambda t:current_evidence(*t),tasks))
    previous=ROOT/"experiments/swarm_initial_state_comparison_v106/aerodynamic_evidence_status.json"
    current=ROOT/"data/raw/swarm_a_slr_v87/esa_level1b_product_definition.pdf"
    body=dict(frozen_0601_evidence_sha256=sha(previous.read_bytes()),
              existing_0601=json.loads(previous.read_bytes()),current_products=fetched,
              definition_sha256=sha(current.read_bytes()),
              definition_scope="Existing SW-RS-DSC-SY-0007 PDF gives spacecraft mass and raw attitude/force fields. No version-matched AD05/0601 mapping proven.",
              AUXAORBMAN="Named in processing metadata. No corresponding public original and no codebook verified.",
              Maneuver_Id_4="UNKNOWN",Flags_q="UNKNOWN at the required product-version level",
              SyncStatus="UNKNOWN at the required product-version level",
              mass_schedule_gate="BLOCKED: no verified applicable 0601 quality rule",
              new_propagation_mass="400.4 kg artificial scalar on historical engineering arc",
              effective_area="UNKNOWN: outer geometry, occultation and basis unresolved",
              actual_Cd="UNKNOWN",net_thrust="UNKNOWN",
              force_interpretation="m_SC kg; dt_thr seconds (on-time); f_thr combined nominal mN. Neither an event count nor net actual impulse.")
    with (EX/"aerodynamic_maneuver_status.json").open("x") as handle:
        json.dump(body,handle,indent=2)
    print({k:v.get("rows",v.get("failure")) for k,v in fetched.items()},flush=True)

if __name__=="__main__":
    main()
