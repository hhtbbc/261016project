"""Validate live FAST payloads and emit a fail-closed admission decision."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import csv
import hashlib
import json
from pathlib import Path
import resource
import time
from xml.etree import ElementTree
import zipfile

from astropy.time import Time

from collect_swarm_operational_inputs_v108 import EX,RAW,RES,ROOT,MiB,dump
from evaluation.sp3_reader import read_sp3
from orbit.frames import configure_time_data,gps_calendar_to_time


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def table(path, rows):
    with path.open("x",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verify(label, rec):
    path=RAW/rec["file"]
    if sha(path)!=rec["sha256"]:
        raise ValueError("FAST archive SHA mismatch")
    entries={}
    with zipfile.ZipFile(path) as package:
        members=package.infolist()
        if sum(x.file_size for x in members)>64*MiB or package.testzip() is not None:
            raise ValueError("FAST archive integrity or extraction cap")
        for member in members:
            file=Path(member.filename)
            ext=file.suffix.lower()
            if ext not in (".sp3",".hdr"):
                continue
            if file.name!=member.filename or file.stem!=path.stem or ext in entries:
                raise ValueError("Unexpected FAST archive member")
            content=package.read(member)
            target=RAW/file.name
            with target.open("xb") as out:
                out.write(content)
            entries[ext]=dict(filename=file.name,sha256=hashlib.sha256(content).hexdigest(),
                              bytes=len(content),CRC32=f"{member.CRC:08x}")
    if set(entries)!={".sp3",".hdr"}:
        raise ValueError("Missing FAST native payload")
    sp3=read_sp3(RAW/entries[".sp3"]["filename"])
    hdr=ElementTree.parse(RAW/entries[".hdr"]["filename"]).getroot()
    start,end=gps_calendar_to_time([sp3.epochs[0],sp3.epochs[-1]])
    version=hdr.findtext(".//File_Version")
    family=hdr.findtext(".//File_Type")
    if (sp3.satellite_id,sp3.time_system,sp3.interval_s,version,family)!=(
          "L47","GPS",1.0,"0602","GPSANAV_1B" if label=="GPSxNAV" else "MODA_SC_1B"):
        raise ValueError("Wrong FAST product identity")
    for epoch,key in ((start,"Validity_Start"),(end,"Validity_Stop")):
        expected=Time(hdr.findtext(f".//{key}").removeprefix("UTC="),scale="utc")
        if abs((epoch-expected).sec)>1e-6:
            raise ValueError(f"GPS converted epoch does not match HDR {key}")
    headers={k.lower():v for k,v in rec["response_headers"]}
    native_end_datetime=end.to_datetime(timezone=timezone.utc)
    client=datetime.fromisoformat(rec["received_complete_UTC"])
    date_header=headers.get("date")
    return dict(product=label,product_version=version,satellite="Swarm-A / L47 / 39452",
        ZIP=rec["file"],ZIP_SHA256=rec["sha256"],members=entries,format=f"SP3-{sp3.version} PV",
        native_time_system="GPS",frame_header=sp3.frame,reference_point="UNRESOLVED",
        units_in_file=["km","dm/s"],cadence_s=sp3.interval_s,native_PV_epochs=len(sp3.epochs),
        native_start_UTC=start.isot,native_end_UTC=end.isot,
        HDR_created_UTC=hdr.findtext(".//Creation_Date").removeprefix("UTC="),
        directory_mtime_UTC=datetime.fromtimestamp(rec["directory_mtime_unix"],timezone.utc).isoformat(),
        HTTP_Date=date_header,HTTP_Last_Modified=headers.get("last-modified"),
        request_start_local_wall_UTC=rec["request_start_UTC"],received_complete_local_wall_UTC=rec["received_complete_UTC"],
        last_sample_to_local_receipt_s=(client-native_end_datetime).total_seconds(),
        local_receipt_minus_HTTP_Date_s=(client-parsedate_to_datetime(date_header)).total_seconds() if date_header else None,
        formal_publication_UTC=None,
        quality_indicator=hdr.findtext(".//Quality_Indicator"),epoch_covariance=None,
        inputs=[item.text for item in hdr.findall(".//File_Name") if item.text and item.text!=path.stem])


def main():
    start=time.perf_counter()
    table_eop,_=configure_time_data()
    rec=read(EX/"actual_reception_receipt.json")
    catalogs=read(EX/"fast_directory_audit.json")
    assets={}
    for label,entry in rec["assets"].items():
        if entry.get("received_complete_UTC"):
            assets[label]=verify(label,entry)
    days={str(v["native_end_UTC"])[:10] for v in assets.values()}
    newest_sp3=[row["name"] for row in catalogs["latest"]["SP3COM"]]
    dump(EX/"native_fast_product_receipts.json",dict(assets=assets,
        shared_input_names=sorted(set.intersection(*(set(a["inputs"]) for a in assets.values()))) if assets else [],
        clock_state_at_intake=rec["clock_after"]["ntp_kernel_state"],
        latest_OPER_MOD=[row["name"] for row in catalogs["latest"]["OPER_MOD"]],
        latest_final_SP3=newest_sp3,FAST_native_end_days=sorted(days)))
    frame_rows=[
        dict(product="GPSxNAV 0602",file_identity=assets.get("GPSxNAV",{}).get("ZIP"),
             actual_frame=assets.get("GPSxNAV",{}).get("frame_header"),authoritative_conclusion="WGS84 described at product level; concrete ITRF realization unverified",
             reference_point="UNKNOWN",unit_time="GPS km dm/s",conversion="BLOCKED",authority_asset="esa_NAV_definition.html; existing ESA Level 1B definition"),
        dict(product="FAST MOD 0602",file_identity=assets.get("FAST_MOD",{}).get("ZIP"),
             actual_frame=assets.get("FAST_MOD",{}).get("frame_header"),authoritative_conclusion="IGS08 is aligned to ITRF2008; generic realization facts do not certify the specific orbit product bridge",
             reference_point="UNKNOWN; ORB:CoN does not designate spacecraft CoM",unit_time="GPS km dm/s",
             conversion="BLOCKED",authority_asset="igs_igs08.pdf; esa_MOD_definition.html"),
        dict(product="SP3COM 0203",file_identity="V107 IGc20 product, not the latest-window reference",
             actual_frame="IGc20",authoritative_conclusion="IGS datum alignment parameters to ITRF2020/IGS20 are zero; reference frame statement separate from orbit processing semantics",
             reference_point="CoM product definition",unit_time="GPS km dm/s",
             conversion="BLOCKED for joint comparison until exact 6 h matching file and source bridge",
             authority_asset="igs_igc20.html; esa_COM_definition.html"),
    ]
    table(EX/"frame_reference_point_audit.csv",frame_rows)
    latest=Time(table_eop["MJD"][-1].value,format="mjd",scale="utc").isot
    dump(EX/"formal_gate_check.json",dict(status="BLOCKED",formal_origin_UTC=None,formal_propagation_count=0,RHS=0,
        gates={
          "01_FAST_receipt":dict(status="BLOCKED_AT_ORIGIN",bytes_received=bool(assets),
               evidence="Both read-only adjtimex samples have TIME_ERROR; UTC uncertainty unverified; t0 unset."),
          "02_TLE_receipt":dict(status="BLOCKED",evidence="No same-window TLE intake for these unadmitted FAST inputs."),
          "03_frame_and_reference_point":dict(status="BLOCKED",evidence="GPSxNAV realization and both FAST reference points are unresolved; no certified product-level IGS08 to IGc20 bridge."),
          "04_common_6D_state":dict(status="BLOCKED",evidence="No authorized frame/point bridge or origin state receipts. Existing frozen EOP is also outside the December window.",frozen_IERS_B_last_UTC=latest),
          "05_weather":dict(status="BLOCKED",evidence="Current/future 3-hour Ap and forecast flux scale proof missing. No real OPERATIONAL_CAUSAL driver frozen."),
          "06_dynamics":dict(status="PASS_PROTOCOL_ONLY",evidence="Unified V106 compiled EGM2008 40 and historical force settings identified; not run."),
          "07_SP3_reference":dict(status="BLOCKED",evidence="Latest final SP3 listing ends in October; no complete December-window final archive.",latest_SP3=newest_sp3),
          "08_freeze":dict(status="BLOCKED",evidence="Protocol is fixed, but a formal experiment freeze requires every input receipt and a common t0.")
        }))
    dump(RES/"resource_usage.json",dict(intake_wall_s=rec["wall_s"],intake_peak_RSS_MiB=rec["peak_RSS_MiB"],
        intake_FAST_body_bytes=sum(i.get("bytes",0) for i in rec["assets"].values()),
        audit_wall_s=time.perf_counter()-start,audit_peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        formal_RK45_calls=0,formal_RHS=0,end_to_end_speedup="END_TO_END_SPEEDUP_NOT_YET_MEASURED"))
    print(assets.keys(),latest,flush=True)


if __name__=="__main__":
    main()
