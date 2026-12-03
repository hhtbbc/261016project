"""Read the five retained FAST CDFs and emit the V81 UTC audit."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

import cdflib
import numpy as np

OUT = Path("experiments/thermosphere_val4_fast_event_aurora_v81")
LOCAL = OUT / "data_local"
DAY7 = "1997-02-07"
DAY9 = "1997-02-09"
WINDOWS = {
    DAY7: ("20:52:32.500", "20:52:35.700"),
    DAY9: ("08:21:00.000", "08:23:20.000"),
}
PRODUCT = "https://spdf.gsfc.nasa.gov/pub/data/fast/"
CDF_FILES = {
    "fa_esa_l2_eeb_19970207204104_01843_v02.cdf": 10475203,
    "fa_esa_l2_eeb_19970207225053_01844_v02.cdf": 11159924,
    "fast_hr_dcb_19970207201544_01843_v02.cdf": 21854050,
    "fa_esa_l2_eeb_19970209081116_01859_v02.cdf": 8279808,
    "fast_hr_dcb_19970209074657_01859_v02.cdf": 20702770,
}


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + "\n")


def utc_array(cdf, variable):
    return cdflib.cdfepoch.to_datetime(cdf.varget(variable))


def times(day):
    return [np.datetime64(day + "T" + t, "ns") for t in WINDOWS[day]]


def files_for_day(day):
    next_day = str(np.datetime64(day) + np.timedelta64(1, "D"))
    compact = [v.replace("-", "") for v in (day, next_day)]
    url = ("https://cdaweb.gsfc.nasa.gov/WS/cdasr/1/dataviews/sp_phys/"
           f"datasets/FA_ESA_L2_EEB/orig_data/{compact[0]}T000000Z,{compact[1]}T000000Z")
    with urlopen(url, timeout=15) as response:
        root = ElementTree.fromstring(response.read(40000))
    return [
        {item.tag.split("}")[-1]: item.text for item in f}
        for f in root.findall("{*}FileDescription")
        if day.replace("-", "") in f.find("{*}Name").text.split("/")[-1]
    ]


def receipt(path, t):
    actual = path.stat().st_size
    assert actual == CDF_FILES[path.name], path
    prefix = "esa/l2/eeb" if path.name.startswith("fa_esa") else "dcf/l2/dcb"
    return {
        "file": path.name, "bytes": actual,
        "url": f"{PRODUCT}{prefix}/1997/02/{path.name}",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "epoch_start": str(t[0]), "epoch_end": str(t[-1]), "records": len(t),
    }


def particle_stats(cdf, t, day):
    left, right = times(day)
    lo, end = np.searchsorted(t, [left, right], side="left")
    end = int(end)
    dt = np.diff(t[lo:end]).astype("timedelta64[ns]").astype(float) / 1e9
    def values(name):
        return cdf.varget(name, startrec=int(lo), endrec=end - 1)
    fmt = {v: sorted(set(map(int, values(v)))) for v in
           ("nbins", "nenergy", "mode_ind", "bins_ind", "valid", "data_quality")}
    mask = cdf.varget("bins")
    assert fmt["bins_ind"] == [0]
    width, flux = values("denergy_full"), values("eflux")
    in_domain = width > 0
    bins = mask > 0
    native_width = cdf.varget("denergy")[0] > 0
    assert native_width.shape == bins.shape
    flagged_active = ~bins & native_width
    return {
        "first_in_diagnostic": str(t[lo]), "last_in_diagnostic": str(t[end-1]),
        "previous_record": str(t[lo-1]), "next_record": str(t[end]),
        "records": int(end-lo), "median_sample_spacing_s": float(np.median(dt)),
        "max_internal_gap_s": float(max(dt)),
        "largest_gap_edges": [str(t[lo+int(np.argmax(dt))]), str(t[lo+int(np.argmax(dt))+1])],
        "format": fmt, "eflux_shape": list(flux.shape),
        "median_integration_s": float(np.median(values("time_delta"))),
        "bins_mask_shape": list(mask.shape),
        "native_angle_mask_zero_cells_including_padding": int(np.count_nonzero(mask == 0)),
        "native_active_mask_zero_cells": int(flagged_active.sum()),
        "native_active_mask_zero_cells_by_direction": flagged_active.sum(axis=1).tolist(),
        "native_angles_with_some_flagged_energies_zero_based": np.where(flagged_active.any(axis=1))[0].tolist(),
        "native_angles_all_masked_zero_based": np.where((~(bins & native_width)).all(axis=1))[0].tolist(),
        "finite_positive_width_grid_cells": int(np.count_nonzero(in_domain & np.isfinite(flux))),
        "positive_width_fill_value_count": int(np.count_nonzero(in_domain & (flux == np.float32(-1e31)))),
        "energy_centers_eV_on_positive_width": [
            float(np.min(values("energy_full")[in_domain])),
            float(np.max(values("energy_full")[in_domain])),
        ],
        "units": cdf.varattsget("eflux")["UNITS"],
        "calibration_fields": ["bins", "bins_ind", "theta", "dtheta", "theta_shift",
                               "geom_factor", "gf", "gf_ind", "eff", "dead", "bkg", "sc_pot",
                               "pitch_angle", "domega", "energy_full", "denergy_full"],
    }


def magnetic_stats(cdf, t, day):
    start, stop = times(day)
    lo, end = map(int, np.searchsorted(t, [start, stop]))
    mag = cdf.varget("B_GEI", startrec=lo, endrec=end - 1)
    flags = cdf.varget("MAG_QUAL_FLAG", startrec=lo, endrec=end - 1)
    ephem = utc_array(cdf, "Ephemeris_Epoch")
    spin = utc_array(cdf, "Spin_Epoch")
    center = np.datetime64(day + ("T20:52:34" if day == DAY7 else "T08:22:00"))
    ip = int(np.argmin(abs(ephem - center)))
    position = cdf.varget("pos_gei")[ip]
    im = int(np.argmin(abs(t[lo:end] - center)))
    radial_cosine = np.dot(mag[im], position) / (np.linalg.norm(mag[im]) * np.linalg.norm(position))
    return {
        "field_radial_cosine_nearest_center": float(radial_cosine),
        "nearest_B_GEInT": mag[im].tolist(),
        "nearest_B_utc": str(t[lo+im]),
        "joined_magnetic_window_rows": end-lo,
        "mag_quality_flags": sorted(set(map(int, flags))),
        "B_GEI_nT_norm_range": [float(v) for v in (np.linalg.norm(mag, axis=1).min(), np.linalg.norm(mag, axis=1).max())],
        "median_magnetic_spacing_s": float(np.median(np.diff(t[lo:end]).astype(float)) / 1e9),
        "nearest_ephemeris_utc": str(ephem[ip]),
        "nearest_alt_km": float(cdf.varget("alt")[ip]),
        "nearest_MLT": float(cdf.varget("mlt")[ip]),
        "nearest_gei_pos": cdf.varget("pos_gei")[ip].tolist(),
        "orbit": int(cdf.varget("Orbit")[ip]),
        "ephemeris_utc": [str(ephem[0]), str(ephem[-1])],
        "spin_utc": [str(spin[0]), str(spin[-1])],
        "attitude_fields": ["Spin_Epoch", "Spin_Phase", "Spin_Axis", "Spin_Phase_Delta"],
    }


def main():
    particles, field = {}, {}
    for name in CDF_FILES:
        path = LOCAL / name
        cdf = cdflib.CDF(path, validate=True)
        is_particle = name.startswith("fa_esa")
        t = utc_array(cdf, "epoch" if is_particle else "Epoch")
        assert (np.diff(t) >= np.timedelta64(0, "ns")).all()
        info = receipt(path, t)
        day = DAY7 if "19970207" in name else DAY9
        start, stop = times(day)
        if t[0] <= start < stop <= t[-1]:
            info["diagnostic"] = (particle_stats if is_particle else magnetic_stats)(cdf, t, day)
        (particles if is_particle else field)[name] = info
    save("particle_file_manifest.json", {"product": "FA_ESA_L2_EEB", "doi": "10.48322/m36d-wr84",
        "files": list(particles.values()), "science_cdf_bytes_total": sum(CDF_FILES.values())})
    save("magnetic_field_manifest.json", {"product": "FAST_HR_DCB", "doi": "10.48322/86pq-hb06",
        "coordinate_frame": "GEI for B_GEI", "files": list(field.values())})
    with (OUT / "event_utc_match.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["date", "file", "bytes", "archive_start", "archive_end",
                         "direct_epoch_start", "direct_epoch_end", "scope"])
        for day in (DAY7, DAY9):
            for r in files_for_day(day):
                name = r["Name"].split("/")[-1]
                p = particles.get(name, {})
                writer.writerow([day, name, r["Length"], r["StartTime"], r["EndTime"],
                    p.get("epoch_start", ""), p.get("epoch_end", ""),
                    "SOURCE_CDF_EPOCH" if p else "CDAS_FILE_METADATA_ONLY"])


if __name__ == "__main__":
    main()
