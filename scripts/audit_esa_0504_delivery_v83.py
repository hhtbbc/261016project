"""Read the supplied 0504 archives and 0301 time/quality only."""
import csv
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import stat
import xml.etree.ElementTree as ET
import zipfile

from cdflib import CDF, cdfepoch
import numpy as np
from pypdf import PdfReader

from evaluation.sp3_reader import read_sp3
from orbit.frames import configure_time_data, gps_calendar_to_time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments/thermosphere_esa_0504_sp3_mainline_v83"
STAGE = ROOT / "data/raw/esa_0504_official_delivery_v83"
DAYS = ("2021-06-21", "2022-06-21")
V82 = ROOT / "experiments/thermosphere_mainline_swarm_readiness_v82"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(name, value):
    (OUT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n")

def table(name, rows):
    with (OUT/name).open("w",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def stem(day):
    d=day.replace("-","")
    return f"SW_OPER_MODA_SC_1B_{d}T000000_{d}T235959_0504"

def discovery():
    names=["sys_email (7).pdf",*(stem(d)+".ZIP" for d in DAYS)]
    scopes=[ROOT,*sorted((p for p in ROOT.iterdir() if p.is_dir() and not p.is_symlink()),key=lambda p:p.name)]
    hits={name:[] for name in names}
    for scope in scopes:
        for p in scope.iterdir():
            for name in names:
                if p.name.casefold()==name.casefold():
                    hits[name].append(str(p.relative_to(ROOT)))
    rows=[]
    for name in names:
        p=ROOT/name
        assert p.is_file() and p.resolve()==p and name in hits[name], name
        raw=p.read_bytes()
        assert (raw.startswith(b"%PDF-") if p.suffix.lower()==".pdf" else zipfile.is_zipfile(p))
        rows.append(dict(file=name,bytes=len(raw),SHA256=sha(raw),hits=hits[name]))
    save("attachment_discovery.json",dict(location="project root",scanned=[str(p.relative_to(ROOT)) for p in scopes],files=rows))
    pdf=PdfReader(ROOT/names[0])
    text="\n".join(p.extract_text() for p in pdf.pages)
    assert len(pdf.pages)==1 and all(stem(d)+".sp3" in text for d in DAYS)
    assert "27-11-2026 08:32:32" in text and "Run by: Enrica Cocco" in text
    assert "Request for Historical Swarm-A MODA_SC Baseline 0504 Orbit Products" in text
    save("esa_email_evidence.json",dict(pdf=names[0],SHA256=rows[0]["SHA256"],pages=len(pdf.pages),
         pdf_record="2026-11-27 08:32:32 CET system report; request body seeks exact 0504, metadata and provenance",
         pdf_operator="Enrica Cocco (report operator field)",pdf_embedded_attachments=list(pdf.attachments),
         requested_sp3_from_pdf=[stem(d)+".sp3" for d in DAYS],zip_names_from_files=names[1:],
         delivery_claim="USER_RELAYED_EOHELP_2026-12-02_12:23:23_CET_RITM0145604",
         followup_claim="USER_RELAYED_12:25:03_NO_TECHNICAL_CONTENT",
         pdf_independently_authenticates_december_delivery=False,
         technical_links_user_supplied=["https://earth.esa.int/eogateway/documents/20142/37627/swarm-level-1b-processor-algorithms.pdf","https://swarmhandbook.earth.esa.int/catalogue/sw_dnsxpod_2_"]))
    return rows

def safe_members(zipped, prefix):
    members=zipped.infolist()
    assert len(members)==3 and len({m.filename.casefold() for m in members})==3
    assert sum(m.file_size for m in members)<=24_000_000
    for m in members:
        name=m.filename
        kind=stat.S_IFMT(m.external_attr>>16)
        assert not m.is_dir() and kind in (0,stat.S_IFREG)
        assert Path(name).name==name and not any(c in name for c in ("\\",":","\x00")) and name not in (".","..")
        assert m.file_size<=22_000_000 and m.compress_size>0 and m.file_size/m.compress_size<=32
        assert not (m.flag_bits & 1) and m.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
    names={m.filename for m in members}
    assert {prefix+".sp3",prefix+".HDR"}<=names and sum(n.endswith(".EEF") for n in names)==1
    return members

def ingest(day):
    prefix=stem(day)
    p=ROOT/(prefix+".ZIP")
    target=STAGE/prefix
    assert target.resolve()==target
    manifest=[]
    with zipfile.ZipFile(p) as z:
        members=safe_members(z,prefix)
        assert z.testzip() is None
        blobs={m.filename:z.read(m) for m in members}
    hdr=ET.fromstring(blobs[prefix+".HDR"])
    eef=ET.fromstring(next(v for k,v in blobs.items() if k.endswith(".EEF")))
    fixed=hdr.find("Fixed_Header")
    checks={"File_Name":prefix,"Mission":"Swarm","File_Type":"MODA_SC_1B","File_Version":"0504",
            "Validity_Period/Validity_Start":"UTC="+day+"T00:00:00",
            "Validity_Period/Validity_Stop":"UTC="+day+"T23:59:59"}
    assert all(fixed.findtext(k)==v for k,v in checks.items())
    size=len(blobs[prefix+".sp3"])
    assert int(hdr.findtext("Variable_Header/MPH/Tot_Size"))==size
    assert eef.findtext(".//Product_Quality")=="VALID_PRODUCT"
    target.mkdir(parents=True,exist_ok=True)
    for m in members:
        raw=blobs[m.filename]
        path=target/m.filename
        assert path.resolve()==path
        if path.exists():
            assert path.is_file() and path.read_bytes()==raw
        else:
            with path.open("xb") as stream: stream.write(raw)
        manifest.append(dict(date=day,archive=p.name,member=m.filename,bytes=m.file_size,
                             compressed_bytes=m.compress_size,CRC32=f"{m.CRC:08x}",SHA256=sha(raw)))
    info=dict(date=day,archive=p.name,archive_SHA256=sha(p.read_bytes()),ZIP_CRC="PASS",member_count=len(members),
         HDR_creation=fixed.findtext("Source/Creation_Date"),HDR_creator=fixed.findtext("Source/Creator"),
         HDR_creator_version=fixed.findtext("Source/Creator_Version"),HDR_payload_crc=hdr.findtext("Variable_Header/MPH/CRC"),
         HDR_payload_bytes=size,EEF_quality="VALID_PRODUCT")
    return target/(prefix+".sp3"),manifest,info

def audit_sp3(day,path):
    orb=read_sp3(path)
    lines=path.read_text(encoding="ascii").splitlines()
    first=lines[0].split()
    assert lines[-1].strip()=="EOF" and first[0].startswith("#cV")
    assert orb.satellite_id=="L47" and orb.time_system=="GPS" and orb.frame=="IGS08"
    assert orb.interval_s==1 and orb.declared_epochs==86400
    header=lines[:next(i for i,l in enumerate(lines) if l.startswith("*"))]
    assert len(header)==22 and header[1].startswith("##")
    assert lines[2][9:12]=="L47" and int(lines[2][3:6])==1 and int(lines[7][9:12])==6
    for tag,length in (("%c",2),("%f",2),("%i",2),("/*",4),("++",5)):
        assert sum(l.startswith(tag) for l in header)==length
    assert len(lines)==22+3*orb.declared_epochs+1
    for index in range(22,len(lines)-1,3):
        assert lines[index].startswith("*") and lines[index+1].startswith("PL47") and lines[index+2].startswith("VL47")
    p=lines[23:-1:3]; v=lines[24:-1:3]
    week=lines[1].split()
    utc=gps_calendar_to_time(orb.epochs)
    gps_start=int(week[1])*604800+float(week[2])
    assert abs(utc[0].gps-gps_start)<1e-7
    assert abs(utc[0].mjd-(float(week[4])+float(week[5])-18/86400))<1e-8
    assert abs((utc[-1]-utc[0]).sec-86399)<1e-7
    utc.precision=9
    epoch=utc.to_datetime().astype("datetime64[ns]")
    assert np.array_equal(epoch,np.datetime64(day)+np.arange(86400)*np.timedelta64(1,"s"))
    headers=dict(date=day,SP3_version=orb.version,record_mode="V",frame=orb.frame,frame_realization="IGS realization of ITRF2008",
       reference_frame_epoch_year=2005.0,reference_epoch_source="NOAA NGS frame documentation; no separate epoch in SP3",
       time_system=orb.time_system,gps_first=orb.epochs[0].isoformat(),gps_last=orb.epochs[-1].isoformat(),
       UTC_first=str(epoch[0]),UTC_last=str(epoch[-1]),interval_s=orb.interval_s,declared_epochs=orb.declared_epochs,
       satellite="L47",satellite_count=1,agency=first[-1],orbit_type=first[-2],data_used=first[-4],
       accuracy_exponent=6,nominal_header_accuracy_mm=64,position_sigma_base=0,clock_sigma_base=0,
       reference_point="UNVERIFIED_FOR_EXACT_0504",clock_units="P microseconds; V 1e-4 microseconds per second",
       position_units="km",velocity_units="dm/s",header_comment_scope="ESOC/NAPEOS BAHN; PCV IGS08_1663",
       source_SHA256=sha(path.read_bytes()))
    quality=dict(date=day,P_records=len(p),V_records=len(v),duplicate_epochs=0,gaps=0,missing_XYZ_sentinel=0,
      eof_count=1,missing_P_clock=sum(float(l[46:60])>=999999 for l in p),
      missing_V_clock_rate=sum(float(l[46:60])>=999999 for l in v),
      position_sigma_rows_nonblank=sum(bool(l[60:73].strip()) for l in p),
      clock_event_flags=sum(l[74:75]=="E" for l in p),clock_prediction_flags=sum(l[75:76]=="P" for l in p),
      maneuver_flags=sum(l[78:79]=="M" for l in p),orbit_prediction_flags=sum(l[79:80]=="P" for l in p),
      other_P_flag_tails=sum(bool(l[74:80].strip()) for l in p),
      velocity_norm_min_m_s=float(np.linalg.norm(orb.velocities_m_s,axis=1).min()),
      velocity_norm_max_m_s=float(np.linalg.norm(orb.velocities_m_s,axis=1).max()),
      status="IDENTITY_PV_TIME_PASS_REFERENCE_POINT_NOT_PROVEN")
    assert np.all(np.abs(orb.velocities_m_s)<99999.9)
    return headers,quality,epoch

def match_time(day,epochs,v82):
    datestr=day.replace("-","")
    stem0301=f"SW_OPER_DNSAPOD_2__{datestr}T000000_{datestr}T235930_0301"
    top=ROOT/"data/raw/thermosphere_summer_data_handoff_v39/accepted"/(stem0301+".ZIP")
    cdf_path=top/(stem0301+".cdf")
    hdr_path=top/(stem0301+".HDR")
    assert sha(cdf_path.read_bytes())==v82["CDF_SHA256"] and sha(hdr_path.read_bytes())==v82["HDR_SHA256"]
    actual_sp3=stem(day)+".sp3"
    hdr=ET.parse(hdr_path)
    assert sum(e.text==actual_sp3 for e in hdr.iter("File_Name"))==1
    c=CDF(cdf_path)
    assert c.globalattsget()["TIME SYSTEM"]==["UTC"]
    utc=cdfepoch.to_datetime(c.varget("time"))
    flags=c.varget("validity_flag")
    assert len(utc)==2880 and len(np.unique(utc))==2880 and (flags==0).all()
    common=np.intersect1d(epochs,utc)
    assert len(common)==2880
    return dict(date=day,role="TIME_ONLY_NO_COORDINATE_COMPARISON",SP3_epochs=len(epochs),DNS0301_nominal_epochs=len(utc),
      common_exact_UTC=len(common),DNS0301_unmatched=0,SP3_not_selected_at_30s=len(epochs)-len(common),DNS0301_duplicates=0,
      first_common_UTC=str(common[0]),last_common_UTC=str(common[-1]),time_delta_RMS_s=0,time_delta_P95_s=0,time_delta_max_s=0,
      interpolation=False,matching_fraction_DNS0301=1.0,DNS0301_CDF_SHA256=v82["CDF_SHA256"],DNS0301_HDR_SHA256=v82["HDR_SHA256"],
      accessed_data_variables="time|validity_flag",HDR_SP3_direct_reference=actual_sp3)

def main():
    assert OUT.resolve()==OUT and STAGE.resolve()==STAGE
    discovery()
    _,meta=configure_time_data()
    all_rows,integrity,headers,quality,matched=[],[],[],[],[]
    with (V82/"independent_date_metadata.csv").open() as f:
        v82={r["date"]:r for r in csv.DictReader(f)}
    for day in DAYS:
        path, members, crc=ingest(day)
        hdr,q,utc=audit_sp3(day,path)
        all_rows.extend(members)
        integrity.append(crc)
        headers.append(hdr)
        quality.append(q)
        matched.append(match_time(day,utc,v82[day]))
    table("archive_inventory.csv",all_rows)
    save("archive_integrity.json",integrity)
    table("sp3_header_audit.csv",headers)
    table("sp3_epoch_quality.csv",quality)
    table("sp3_0301_common_epoch_match.csv",matched)
    save("time_data_receipt.json",{k:dict(SHA256=meta[k]["sha256"]) for k in ("iers_b","leap_seconds")})

if __name__=="__main__":
    main()
