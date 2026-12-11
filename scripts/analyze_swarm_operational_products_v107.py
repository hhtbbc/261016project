"""Audit actual epochs, release evidence and lineage without constructing operational states."""
import time
import hashlib
from xml.etree import ElementTree

from astropy.time import Time,TimeDelta
import numpy as np

from audit_swarm_operational_sources_v107 import EX,RAW,RES
from evaluation.sp3_reader import read_sp3
from orbit.frames import configure_time_data,check_eop,gps_calendar_to_time
from run_swarm_high_degree_gravity_v105 import prior


def read_asset(asset):
    started=time.perf_counter()
    p=asset["members"][".sp3"]
    h=asset["members"][".hdr"]
    path=RAW/p["name"]
    hdr_path=RAW/h["name"]
    if prior.sha(path)!=p["sha256"] or prior.sha(hdr_path)!=h["sha256"]:
        raise ValueError("Product member SHA changed")
    orbit=read_sp3(path)
    hdr=ElementTree.parse(hdr_path).getroot()
    utc=gps_calendar_to_time(orbit.epochs)
    if orbit.satellite_id!="L47" or orbit.time_system!="GPS":
        raise ValueError("Unadmitted satellite or time system")
    start=hdr.findtext(".//Validity_Start").removeprefix("UTC=")
    if abs((utc[0]-Time(start,scale="utc")).sec)>1e-6:
        raise ValueError("GPS to UTC independent HDR agreement failed")
    input_names=[n.text for n in hdr.findall(".//Input_Product_List//File_Name") if n.text]
    if not input_names:
        input_names=[n.text for n in hdr.findall(".//File_Name") if n.text and n.text!=path.stem]
    meta=dict(filename=asset["filename"],version=hdr.findtext(".//File_Version"),
        sha256=p["sha256"],HDR_sha256=h["sha256"],archive_sha256=asset["sha256"],
        GPS_native=True,frame_header=orbit.frame,format=f"SP3-{orbit.version} PV",satellite=orbit.satellite_id,
        epoch_count=len(utc),cadence_s=orbit.interval_s,first_UTC=utc[0].isot,last_UTC=utc[-1].isot,
        HDR_creation_UTC=hdr.findtext(".//Creation_Date").removeprefix("UTC="),server_mtime_UTC=asset["mtime_UTC"],
        publication_UTC=None,quality_header=hdr.findtext(".//Quality_Indicator"),
        covariance=None,sensor="Swarm-A onboard GNSS / shared",read_and_extract_s=time.perf_counter()-started,
        input_file_names=input_names,SP3_zoom_units=["km","dm/s"],SI_units=["m","m/s"])
    return orbit, utc, meta


def earliest_after_proxy(meta,t0):
    # Test all evidence that can be checked. It can never certify publication.
    return all(Time(meta[k],scale="utc")<t0 for k in ("HDR_creation_UTC","server_mtime_UTC"))


def main():
    configure_time_data()
    candidates=prior.read_json(EX/"candidate_windows.json")
    acquisition=prior.read_json(EX/"product_acquisition.json")
    driver=prior.read_json(EX/"frozen_driver_receipt.json")
    rows, timeline, diagnostic, receipts=[],[],[],{}
    for day in candidates["selected"]:
        window=candidates["screened"][day]
        t0=Time(window["t0"],scale="utc")
        check_eop(t0+TimeDelta([0,21600],format="sec"))
        available={}
        for kind in ("GPSxNAV","FAST_MOD","SP3COM"):
            available[kind]=read_asset(acquisition[f"{day}/{kind}"])
        com,comtime,com_meta=available["SP3COM"]
        grid=t0+TimeDelta(np.arange(361)*60,format="sec")
        grid_seconds=np.rint((grid-comtime[0]).sec).astype(int)
        ticks=np.rint((comtime-comtime[0]).sec).astype(int)
        exact=np.isin(grid_seconds,ticks)
        if not exact.all():
            raise ValueError("SP3 evaluation grid is incomplete")
        receipts[day]=dict(t0_UTC=t0.isot,t1_UTC=grid[-1].isot,after_hdr_and_mtime_only=True,
                           exact_SP3_available_epochs=int(np.count_nonzero(exact)),
                           evaluation_only_SP3=com_meta,initials={})
        for kind in ("GPSxNAV","FAST_MOD"):
            orbit,utc,meta=available[kind]
            eligible=np.flatnonzero((utc-t0).sec<=0)
            if len(eligible)==0:
                raise ValueError("No past native P/V")
            index=int(eligible[-1])
            age=float((t0-utc[index]).sec)
            if not 0<=age<=43200 or not earliest_after_proxy(meta,t0):
                raise ValueError("Retrospective endpoint age or metadata cutoff rejected")
            native=np.r_[orbit.positions_m[index],orbit.velocities_m_s[index]]
            if not np.isfinite(native).all() or np.linalg.norm(native[3:])==0:
                raise ValueError("Missing native P/V")
            n=min(index,600)
            position=orbit.positions_m[index-n:index+1]
            velocity=orbit.velocities_m_s[index-n:index+1]
            difference=np.diff(position,axis=0)/orbit.interval_s-(velocity[:-1]+velocity[1:])/2
            error=np.linalg.norm(difference,axis=1)
            diagnostic.append(dict(date=day,product=kind,window_end_UTC=utc[index].isot,n_intervals=n,
                native_PV_closure_RMS_m_s=np.sqrt(np.mean(error**2)),native_PV_closure_P95_m_s=np.percentile(error,95),
                native_PV_closure_max_m_s=error.max(),absolute_position_difference_m=None,absolute_velocity_difference_m_s=None,
                reason="Native closure only; incompatible frame registration/reference points and no certified external accuracy"))
            raw_inputs=sorted(set(meta["input_file_names"]))
            meta.update(native_GPS=str(orbit.epochs[index]),native_UTC=utc[index].isot,age_s=age,
                        native_state_SI=native.tolist(),native_state_SI_sha256=prior_hash(native),
                        GCRS_state=None,reference_point="UNRESOLVED",SP3_reference_frame=com_meta["frame_header"],
                        admission="BLOCKED",availability="AVAILABILITY_UNVERIFIED / RETROSPECTIVE_PRODUCT_DIAGNOSTIC",
                        retro_RK45="BLOCKED: incomplete fixed GFZ drivers, frame and spacecraft point not registered",
                        processing="onboard NAV source, ground GMV packaging" if kind=="GPSxNAV" else "NAPEOS BAHN preliminary MOD")
            receipts[day]["initials"][kind]=meta
            timeline.append(dict(date=day,product=kind,cutoff_proxy_UTC=t0.isot,newest_native_UTC=utc[index].isot,
                                  HDR_created_UTC=meta["HDR_creation_UTC"],server_file_mtime_UTC=meta["server_mtime_UTC"],
                                  verified_publication_UTC=None,age_s=age,cutoff_verified=False))
            rows.append(dict(date=day,product=kind,version=meta["version"],satellite="Swarm-A/L47/39452",
                             filename=meta["filename"],first_UTC=meta["first_UTC"],last_UTC=meta["last_UTC"],
                             native_UTC=meta["native_UTC"],publication_UTC=None,clock="GPS",frame=orbit.frame,
                             reference_point="UNRESOLVED",position_unit="km",velocity_unit="dm/s",
                             quality=str(meta["quality_header"]),covariance=None,SHA256=meta["sha256"],
                             processing=meta["processing"],lineage="; ".join(raw_inputs),
                             admission=meta["availability"]))
        nav,mod=receipts[day]["initials"].values()
        shared=sorted(set(nav["input_file_names"]) & set(mod["input_file_names"]))
        receipts[day]["shared_FAST_inputs"]=shared
        receipts[day]["shared_evaluation_information"]="Both FAST candidates and final SP3 use Swarm-A onboard GNSS. Final HDR names the OPER MOD and GPSA_RO, not the exact FAST files."
        receipts[day]["driver"]=driver["drivers"][day]
        rows.append(dict(date=day,product="SP3COM",version=com_meta["version"],satellite="Swarm-A/L47/39452",
                     filename=com_meta["filename"],first_UTC=com_meta["first_UTC"],last_UTC=com_meta["last_UTC"],
                     native_UTC=None,publication_UTC=None,clock="GPS",frame=com.frame,reference_point="CoM product contract",
                     position_unit="km",velocity_unit="dm/s",quality=str(com_meta["quality_header"]),covariance=None,
                     SHA256=com_meta["sha256"],processing="TU Delft reduced dynamic",
                     lineage="; ".join(com_meta["input_file_names"]),admission="EVALUATION_ONLY; IGc20 frame header"))
        for label,reason in (("OPER_MOD","Listed in directory and SP3 input, archived publication not verified"),
                             ("TLE","Not acquired for blocked windows; no verified pre-origin publication")):
            rows.append(dict(date=day,product=label,version=None,satellite="Swarm-A/L47/39452",
                filename=None,first_UTC=None,last_UTC=None,native_UTC=None,publication_UTC=None,clock=None,frame=None,
                reference_point=None,position_unit=None,velocity_unit=None,quality=None,covariance=None,SHA256=None,
                processing=reason,lineage=None,admission="NOT_RUN"))
    prior.table(EX/"initial_state_source_matrix.csv",rows)
    prior.table(EX/"product_release_timeline.csv",timeline)
    prior.table(RES/"initial_state_errors.csv",diagnostic)
    prior.dump(EX/"initial_state_receipts.json",receipts)
    prior.dump(EX/"initial_state_availability.json",dict(
        available_at_origin_verified=0,retrospective_candidates=4,selected_window_dates=candidates["selected"],
        strict_operational_qualification=False,actual_NAV_or_FAST_RK45=0,
        release="Neither provider publishing log nor time-stamped delivery receipt is available.",
        independent="Different navigation/processing routes share sensor and raw inputs; precise orbit is a product comparator.",
        blockers=["Publication evidence unavailable","Endpoint frame realization and spacecraft reference-point bridges not validated",
                  "Frozen NRLMSISE-00 input missing GFZ Fobs 2026-05-09 in both centered81 windows"],
        resolution="No gap filling, no frame approximation, no propagation using unadmitted candidates."))
    print(diagnostic,flush=True)


def prior_hash(state):
    return hashlib.sha256(state.astype("<f8").tobytes()).hexdigest()


if __name__=="__main__":
    main()
