"""Acquire bounded official space-weather and frame source evidence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
import json
import re

from collect_swarm_operational_inputs_v108 import EX, RAW, ROOT, KiB, MiB, publish_http_receipt, receive

SOURCES={
    "noaa_45day.txt":("https://services.swpc.noaa.gov/text/45-day-forecast.txt",16*KiB),
    "noaa_3day.txt":("https://services.swpc.noaa.gov/text/3-day-forecast.txt",16*KiB),
    "noaa_45day_product.html":("https://swpc-drupal.woc.noaa.gov/products/45-day-forecast",384*KiB),
    "nrc_fluxtable.txt":("https://www.spaceweather.gc.ca/solar_flux_data/daily_flux_values/fluxtable.txt",3*MiB),
    "nrc_flux_definition.html":("https://www.spaceweather.gc.ca/forecast-prevision/solar-solaire/solarflux/sx-3-en.php",192*KiB),
    "gfz_20260509.json":("https://kp.gfz.de/app/json/?start=2026-05-09T00%3A00%3A00Z&end=2026-05-09T23%3A59%3A59Z&index=Fobs",16*KiB),
    "gfz_formats.html":("https://kp.gfz.de/en/data",512*KiB),
    "igs_igc20.html":("https://lists.igs.org/pipermail/igsmail/2025/008630.html",192*KiB),
    "igs_igs08.pdf":("https://files.igs.org/pub/resource/pubs/IGS08_The_IGS_Realization_of_ITRF2008.pdf",3*MiB),
    "ign_itrf2020.html":("https://itrf.ign.fr/en/solutions/itrf2020",384*KiB),
    "esa_NAV_definition.html":("https://swarmhandbook.earth.esa.int/catalogue/SW_GPSxNAV_1B",384*KiB),
    "esa_MOD_definition.html":("https://swarm-disc.github.io/product-catalogue-tools/SW_MODx_SC_1B.html",192*KiB),
    "esa_COM_definition.html":("https://swarm-disc.github.io/product-catalogue-tools/SW_SP3xCOM_2_.html",192*KiB),
}


def official_forecast(data):
    issue=re.search(r"^:Issued:\s*(.+? UTC)\s*$",data,flags=re.M)
    if not issue:
        raise ValueError("NOAA source has no issue time")
    issued=datetime.strptime(issue[1].strip(),"%Y %b %d %H%M UTC").isoformat()+"Z"
    return issued


def summarize(receipts):
    result={}
    if "sha256" in receipts["noaa_45day.txt"]:
        data=(RAW/"noaa_45day.txt").read_text()
        first,second=data.split("45-DAY F10.7 CM FLUX FORECAST",1)
        def valid(stanza):
            values=[(datetime.strptime(d,"%d%b%y").date().isoformat(),int(v))
                    for d,v in re.findall(r"(\d{2}[A-Z][a-z]{2}\d{2})\s+(\d+)",stanza)]
            if not values:
                raise ValueError("No valid NOAA forecast rows")
            return dict(first=values[0][0],last=values[-1][0],count=len(values))
        result["noaa45"]=dict(issue_UTC=official_forecast(data),daily_Ap=valid(first),daily_F107=valid(second),
                             F107_observed_distance_equivalence="UNVERIFIED",
                             three_hour_Ap=False)
    if "sha256" in receipts["noaa_3day.txt"]:
        data=(RAW/"noaa_3day.txt").read_text()
        rows=[line.split()[0] for line in data.splitlines() if re.match(r"^\d{2}-\d{2}UT",line)]
        result["noaa3"]=dict(issue_UTC=official_forecast(data),three_hour_Kp_rows=len(rows),
                            three_hour_Ap=False)
    if "sha256" in receipts["nrc_fluxtable.txt"]:
        data=(RAW/"nrc_fluxtable.txt").read_text()
        rows=[line.split() for line in data.splitlines() if line.startswith("20260509")]
        result["nrc_gap_date"]=[dict(obs_UTC=f"2026-05-09T{v[1][:2]}:{v[1][2:4]}:{v[1][4:6]}Z",
               observed_sfu=float(v[4]),adjusted_sfu=float(v[5]),receipt_publication_UTC=None) for v in rows]
        result["nrc_substituted_into_gfz"]=False
    if "sha256" in receipts["gfz_20260509.json"]:
        data=json.loads((RAW/"gfz_20260509.json").read_bytes())
        result["gfz_gap_recheck"]=list(zip(data["datetime"],data["Fobs"]))
    return result


def capture_gfz_nowcast():
    base="https://kp.gfz.de/fileadmin/files_for_gfz_cms/"
    names=("Kp_ap_nowcast.txt","Kp_ap_Ap_SN_F107_nowcast.txt")
    receipts={}
    for name in names:
        receipt=receive(name,base+name,64*KiB)
        if receipt.get("sha256"):
            rows=[line.strip() for line in (RAW/name).read_text().splitlines() if line and line[0].isdigit()]
            receipt.update(data_rows=len(rows),latest_binned_source_row=rows[-1] if rows else None,
                availability="Observation/nowcast snapshot; no per-bucket first-publication receipt or future ap forecast")
        receipts[name]=receipt
    publish_http_receipt(EX/"gfz_nowcast_snapshot_receipt.json",receipts)


def main():
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts=dict(zip(SOURCES,pool.map(lambda k:receive(k,*SOURCES[k]),SOURCES),strict=True))
    result=summarize(receipts)
    old_documents=[
        "data/raw/swarm_a_slr_v87/esa_level1b_product_definition.pdf",
        "data/raw/swarm_a_slr_v88/esa_algorithms_retry.pdf",
    ]
    references={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in old_documents}
    publish_http_receipt(EX/"official_source_receipts.json",dict(assets=receipts,findings=result,existing_ESA_raw_evidence=references))
    capture_gfz_nowcast()
    print(result,flush=True)


if __name__=="__main__":
    main()
