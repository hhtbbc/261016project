"""V82 offline audit. The only CDF data reads are the five allowlisted fields."""
import csv
from datetime import date, datetime, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

from cdflib import CDF, cdfepoch
import erfa
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "experiments"
OUT = EX / "thermosphere_mainline_swarm_readiness_v82"
BASE = "a3f689223d0f7d471bf22cbb8cd870fa58e7ec08"
FIELDS = ("time", "latitude", "longitude", "altitude", "validity_flag")
TARGETS = ("2021-06-21", "2022-06-21")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pinned(path):
    content = (ROOT / path).read_bytes()
    assert content == subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT), path
    return content

def published(folder, file):
    path = f"experiments/{folder}/{file}"
    raw = pinned(path)
    return json.loads(raw), path, sha(raw)

def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")

def table(name, rows):
    with (OUT / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def geometry(cdf, name, ledger, day):
    if name not in FIELDS:
        raise ValueError(f"Sealed variable: {name}")
    ledger.append(dict(role="TARGET_METADATA_ONLY", date=day, source=str(cdf.file.relative_to(ROOT)),
                       access=name, temporal_scope="all 2880 metadata records", count=2880))
    return cdf.varget(name)

def swarm_metadata(ledger):
    handoff, link, handoff_hash = published("thermosphere_swarm_summer_metadata_v53", "handoff.json")
    results = []
    for day in TARGETS:
        compact = day.replace("-", "")
        stem = f"SW_OPER_DNSAPOD_2__{compact}T000000_{compact}T235930_0301"
        archive = ROOT / (stem + ".ZIP")
        accepted = ROOT / "data/raw/thermosphere_summer_data_handoff_v39/accepted" / archive.name
        receipt_path = accepted / "receipt.json"
        raw_receipt = receipt_path.read_bytes()
        receipt = json.loads(raw_receipt)
        digest = sha(archive.read_bytes())
        assert archive.resolve() == archive and digest == receipt["SHA256"] == handoff["uploads"][archive.name][0]["SHA256"]
        with zipfile.ZipFile(archive) as zipped:
            assert zipped.testzip() is None
            assert set(zipped.namelist()) == {x["name"] for x in receipt["contract"]["members"]}
            for member in receipt["contract"]["members"]:
                raw = zipped.read(member["name"])
                assert sha(raw) == member["SHA256"]
                assert raw == (accepted / member["name"]).read_bytes()
                assert f'{zipped.getinfo(member["name"]).CRC:08x}' == member["CRC32"]
        path = accepted / (stem + ".cdf")
        hdr = ET.parse(accepted / (stem + ".HDR"))
        fixed = hdr.find("Fixed_Header")
        assert fixed is not None
        for key, expected in {
            "File_Name": stem, "File_Type": "DNSAPOD_2_", "Mission": "Swarm",
            "File_Version": "0301",
            "Validity_Period/Validity_Start": f"UTC={day}T00:00:00",
            "Validity_Period/Validity_Stop": f"UTC={day}T23:59:30",
        }.items():
            assert fixed.findtext(key) == expected, key
        checksum, size, _ = subprocess.check_output(["cksum", str(path)], text=True).split(maxsplit=2)
        assert int(checksum) == int(hdr.findtext("Variable_Header/MPH/CRC"))
        assert int(size) == int(hdr.findtext("Variable_Header/MPH/Tot_Size"))
        cdf = CDF(path)
        attrs = cdf.globalattsget()
        assert attrs["TITLE"] == [stem] and attrs["TIME SYSTEM"] == ["UTC"]
        assert cdf.varinq("time").Data_Type == 31
        for k, unit in {"latitude":"deg","longitude":"deg","altitude":"m"}.items():
            assert cdf.varattsget(k)["UNITS"] == unit
        for k in FIELDS:
            assert cdf.varinq(k).Last_Rec == 2879
        t, lat, lon, alt, flag = (geometry(cdf, k, ledger, day) for k in FIELDS)
        assert all(x.shape == (2880,) for x in (t, lat, lon, alt, flag))
        utc = cdfepoch.to_datetime(t)
        assert np.array_equal(utc, np.datetime64(day) + np.arange(2880)*np.timedelta64(30,"s"))
        valid = np.isfinite(lat) & np.isfinite(lon) & np.isfinite(alt) & (abs(lat)<=90) & (abs(lon)<=180) & (alt>0)
        assert valid.all() and np.isin(flag, [0,1]).all()
        xyz = erfa.gd2gc(2, np.deg2rad(lon), np.deg2rad(lat), alt)
        _, _, wgs_h = erfa.gc2gd(1, xyz)
        p05, p50, p95 = np.percentile(alt, [5,50,95])
        results.append(dict(date=day, role="INDEPENDENT_CANDIDATE_METADATA_ONLY", version="0301",
            records=len(utc), coordinates_valid=int(valid.sum()), flag0=int((flag==0).sum()), flag1=int((flag==1).sum()),
            first_UTC=str(utc[0]), last_UTC=str(utc[-1]), cadence_s=30,
            lat_min_deg=lat.min(), lat_max_deg=lat.max(), lon_min_deg=lon.min(), lon_max_deg=lon.max(),
            Height_GD_min_m=alt.min(), Height_GD_max_m=alt.max(), Height_GD_mean_m=alt.mean(),
            Height_GD_std_population_m=alt.std(), Height_GD_P05_m=p05, Height_GD_median_m=p50, Height_GD_P95_m=p95,
            same_XYZ_WGS84_GRS80_max_diff_mm=np.max(abs(alt-wgs_h))*1000,
            ZIP_name=archive.name, ZIP_SHA256=digest, CDF_SHA256=sha(path.read_bytes()),
            HDR_SHA256=sha((accepted/(stem+".HDR")).read_bytes()), ZIP_CRC="PASS", HDR_CDF_POSIX_CRC=checksum,
            delivery_receipt=str(receipt_path.relative_to(ROOT)), delivery_receipt_SHA256=sha(raw_receipt),
            V53_receipt=link, V53_receipt_SHA256=handoff_hash, official_provenance="UNVERIFIED"))
    return results

def historical(ledger):
    v36, late, cross, early, march23 = (
        published(folder, file) for folder, file in [
        ("thermosphere_causal_shrinkage_development_v36", "parameter_freeze.json"),
        ("causal_density_late_day_v1","correction_parameters.json"),
        ("cross_year_causal_density_validation_v1","correction_parameters.json"),
        ("causal_density_correction_v1","correction_parameters.json"),
        ("causal_density_latitude_correction_v1","correction_parameters.json")])
    coefficients = []
    lambdas = {"Raw":0.0, "Global":1.0, "ShrinkageHalf":0.5}
    def add(day, hour, n, b, src, prior, sample="", background="B14_MAP_A_PROVISIONAL"):
        assert n == 360
        for name, lam in lambdas.items():
            multiplier = float(np.exp(lam*b))
            if prior is not None:
                assert multiplier == prior[name]["multiplier"] and prior[name]["lambda_"]==lam
            coefficients.append(dict(date=day, role="DEVELOPMENT_HISTORY_ONLY", cutoff_UTC=f"{hour:02d}:00",
                history_UTC=f"[{hour-3:02d}:00,{hour:02d}:00)", background=background, N=n,
                b_H=b, method=name, lambda_=lam, multiplier=multiplier, coefficient_source=src[1],
                coefficient_source_SHA256=src[2], history_sample_SHA256=sample,
                status="V36_EXACT_REUSE" if prior else "PRIOR_HISTORY_MEDIAN_REUSE_NO_NEW_FIT"))
        ledger.append(dict(role="DEVELOPMENT_HISTORY_COEFFICIENT_ONLY", date=day, source=src[1],
                           access="b_H, N, prior parameter receipt",temporal_scope=f"[{hour-3:02d}:00,{hour:02d}:00)", count=0))
    for w in v36[0]["windows"]:
        o = w["original"]
        add(w["date"],w["cutoff"],o["n"],o["b"],v36,w["methods"],o["sample_sha256"],"V36_FROZEN_PER_DATE")
    for year in ("2021","2022"):
        for hour in (6,18):
            j = march23[0]
            o = j["Stale06"][year]["coefficient"] if hour==6 else j["Global_and_Latitude"][year]["B14"]["global_fit"]
            assert o["first_UTC"].startswith(f"{year}-03-23T{hour-3:02d}:00")
            assert o["last_UTC"].startswith(f"{year}-03-23T{hour-1:02d}:59:30")
            add(f"{year}-03-23",hour,o["N"],o["b"],march23,None,o["sample_SHA256"])
        j = late[0]["adaptive18"][year]["B14"]
        assert j["first_fit_UTC"].startswith(f"{year}-03-24T15:00") and j["last_fit_UTC"].startswith(f"{year}-03-24T17:59:30")
        add(f"{year}-03-24",18,j["N"],j["b18"],late,None)
    v = cross[0]["adaptive"]["B14"]
    assert v["first_UTC"].startswith("2021-03-24T03:00") and v["last_UTC"].startswith("2021-03-24T05:59:30")
    add("2021-03-24",6,v["N"],v["b_2021"],cross,None)
    o = early[0]["parameters"]["B14"]
    assert o["b"] == cross[0]["transfer"]["b_2022"]
    assert o["calibration_first_UTC"].startswith("2022-03-24T03:00") and o["calibration_last_UTC"].startswith("2022-03-24T05:59:30")
    add("2022-03-24",6,o["calibration_N"],o["b"],early,None)
    return sorted(coefficients,key=lambda x:(x["date"],x["cutoff_UTC"],x["lambda_"]))

def driver_audit():
    manifest, src, receipt = published("thermosphere_independent_event_production_v62","gfz_source_manifest.json")
    path = ROOT / manifest["stored_path"]
    raw = path.read_bytes()
    digest = sha(raw)
    assert digest == manifest["source_sha256"]
    snapshot = {}
    for line in raw.decode().splitlines():
        if line.startswith(("2021 ", "2022 ")):
            cells = line.split()
            day = date(*map(int,cells[:3]))
            assert day not in snapshot
            snapshot[day]=cells
    old, _, _ = published("thermosphere_summer_data_acquisition_v38","download_manifest.json")
    api_pins={}
    for key, info in old["assets"].items():
        if not key.startswith(("Fobs_", "Kp_")):
            continue
        raw_api = (ROOT / info["path"]).read_bytes()
        assert sha(raw_api)==info["SHA256"]
        api_pins[key]=info["SHA256"]
        payload=json.loads(raw_api)
        field=key.split("_")[0]
        assert payload["meta"]["source"]=="GFZ Potsdam"
        for i,(stamp,val) in enumerate(zip(payload["datetime"],payload[field],strict=True)):
            t=datetime.fromisoformat(stamp.replace("Z","+00:00"))
            assert t.utcoffset()==timedelta(0)
            if field=="Kp":
                assert payload["status"][i]=="def" and t.hour%3==0
            ref=float(snapshot[t.date()][25 if field=="Fobs" else 7+t.hour//3])
            assert float(val)==ref, (key,t,ref,val)
    rows=[]
    summary={}
    for target in TARGETS:
        year=date.fromisoformat(target).year
        start=date(year,4,26)
        solar={}
        for i in range(101):
            day=start+timedelta(days=i)
            value=float(snapshot[day][25])
            solar[day]=value
            rows.append(dict(target=target,role="OFFICIAL_HINDCAST_DRIVER_AUDIT", index="Fobs_sfu", UTC=str(day),
                             raw_value=value, status="VALID_OBSERVED" if value>0 else "MISSING_MINUS_ONE",source_SHA256=digest))
        missing_kp=[]
        centers=0
        for j in range(21):
            day=date(year,6,5)+timedelta(days=j)
            cells=snapshot[day]
            centers+=int(all(solar[day+timedelta(days=i)]>0 for i in range(-40,41)))
            for h in range(8):
                stamp=f"{day}T{3*h:02d}:00:00Z"
                val=float(cells[7+h])
                good=cells[27] in ("1","2") and 0<=val<=9
                if not good:
                    missing_kp.append(stamp)
                rows.append(dict(target=target,role="OFFICIAL_HINDCAST_DRIVER_AUDIT",index="Kp_3h",UTC=stamp,raw_value=val,
                                 status="DEFINITIVE" if good else "MISSING_OR_NONDEFINITIVE",source_SHA256=digest))
        gaps=[str(d) for d,v in solar.items() if v<=0]
        summary[target]=dict(Fobs_valid=101-len(gaps), Fobs_gaps=gaps, Kp_valid=168-len(missing_kp),
                             Kp_gaps=missing_kp, centered_81_day_windows=centers)
    return rows,dict(source=src,source_receipt_SHA256=receipt,raw_source_SHA256=digest,V38_API_crosscheck=api_pins,coverage=summary)

def main():
    assert Path.cwd()==ROOT and OUT.resolve()==OUT
    ledger=[]
    metadata=swarm_metadata(ledger)
    coeff=historical(ledger)
    drivers, summary=driver_audit()
    assert len(coeff)==48 and len({(r["date"],r["cutoff_UTC"]) for r in coeff})==16
    assert len(drivers)==538 and len(ledger)==26
    table("independent_date_metadata.csv",metadata)
    table("historical_only_baseline_coefficients.csv",coeff)
    table("data_access_ledger.csv",ledger)
    table("gfz_driver_coverage.csv",drivers)
    write_json("gfz_driver_summary.json",summary)
    write_json("historical_baseline_reuse_audit.json",dict(date_count=8,windows=16,method_rows=48,
        V36_windows_reused=8,B14_history_only_windows_reused=8,missing_windows=0,
        estimator="median(log(observed)-log(model)); b_H reused", new_fits=0,
        historical_raw_density_reads=0,target_density_reads=0,future_density_reads=0))

if __name__=="__main__":
    main()
