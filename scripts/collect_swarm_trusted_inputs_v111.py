"""Receive one explicitly approved, immutable input on an authorized Linux host."""
import argparse
import ctypes
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import select
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

from atmosphere.trusted_intake import input_receipt
from collect_swarm_operational_inputs_v108 import ROOT, dump
from preflight_trusted_intake_v110 import chronyc, snapshot

RAW = ROOT / "data/raw/swarm_operational_orbit_v111"
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class _Timespec(ctypes.Structure):
    _fields_ = [("sec", ctypes.c_long), ("nsec", ctypes.c_long)]


class _TimerSpec(ctypes.Structure):
    _fields_ = [("interval", _Timespec), ("value", _Timespec)]


class ClockStepGuard:
    """Linux timerfd with CANCEL_ON_SET detects a discontinuous wall-clock change."""

    def __init__(self, duration_s):
        libc = ctypes.CDLL(None, use_errno=True)
        self.fd = libc.timerfd_create(time.CLOCK_REALTIME, os.O_CLOEXEC | os.O_NONBLOCK)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "timerfd_create failed")
        timer = _TimerSpec(_Timespec(0, 0), _Timespec(math.ceil(time.time() + duration_s), 0))
        if libc.timerfd_settime(self.fd, 3, ctypes.byref(timer), None) != 0:
            os.close(self.fd)
            raise OSError(ctypes.get_errno(), "timerfd_settime failed")
        self.poll = select.poll()
        self.poll.register(self.fd, select.POLLIN | select.POLLERR)

    def check(self):
        if self.poll.poll(0):
            raise ValueError("Wall-clock discontinuity detected or guard deadline reached")

    def close(self):
        os.close(self.fd)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirect rejected; use the separately approved final HTTPS URL")


def stamp():
    return dict(wall_ns=time.time_ns(), monotonic_ns=time.monotonic_ns(),
                monotonic_raw_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW))


def as_utc(mark):
    micros, _ = divmod(mark["wall_ns"], 1000)
    return EPOCH + timedelta(microseconds=micros)


def transaction_bound(before, after, start, end, policy):
    for field in ("participating_sources", "reference_id", "chronyc_version"):
        if before[field] != after[field]:
            raise ValueError("Chrony source or client identity changed during reception")
    seconds = (end["monotonic_ns"] - start["monotonic_ns"]) / 1e9
    raw = (end["monotonic_raw_ns"] - start["monotonic_raw_ns"]) / 1e9
    wall = (end["wall_ns"] - start["wall_ns"]) / 1e9
    if not 0 < seconds <= policy["max_duration_s"] or not 0 < raw <= policy["max_duration_s"]:
        raise ValueError("Reception exceeded monotonic duration budget")
    if abs(wall - seconds) > policy["clock_jump_tolerance_s"]:
        raise ValueError("Wall clock disagrees with elapsed monotonic time")
    growth = raw * policy["approved_max_utc_drift_ppm"] / 1e6
    if abs(wall - raw) > growth + policy["clock_jump_tolerance_s"]:
        raise ValueError("Wall clock exceeded approved rate allowance")
    if any(age + raw > policy["max_age_s"]
           for age in (before["reference_age_s"], *before["source_ages_s"].values())):
        raise ValueError("Starting clock evidence could go stale during reception")
    bound = max(before["clock_uncertainty_s"], after["clock_uncertainty_s"])
    bound += growth + policy["clock_jump_tolerance_s"] + 1e-6
    if bound > policy["max_error_s"]:
        raise ValueError("Conservative transaction time bound exceeds error budget")
    return bound


def validate_policy(spec):
    url = urlsplit(spec["url"])
    query = parse_qs(url.query, strict_parsing=True)
    if query and not (url.hostname == "swarm-diss.eo.esa.int"
                      and query == {"do": ["download"], "file": [spec.get("esa_path")]}
                      and re.fullmatch(r"swarm/Fast/Level1b/(GPSxNAV|MODx_SC)/Sat_A/[A-Za-z0-9_.-]+",
                                       spec.get("esa_path", ""))
                      and spec["esa_path"].endswith("/" + spec["filename"])):
        raise ValueError("Only the approved public ESA FAST download query is supported")
    if (url.scheme != "https" or url.netloc != spec["approved_host"] or not url.hostname
            or url.username or url.password or url.fragment):
        raise ValueError("Use an explicitly approved HTTPS host and a credential-free URL")
    filename = spec["filename"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", filename):
        raise ValueError("Invalid payload filename")
    for key in ("max_age_s", "max_error_s", "max_duration_s", "clock_jump_tolerance_s",
                "approved_max_utc_drift_ppm"):
        value = spec[key]
        if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid authorized policy value: {key}")
    if (not spec["approved_sources"] or type(spec["max_bytes"]) is not int or spec["max_bytes"] <= 0
            or not spec["authorization_reference"] or not spec["version"]):
        raise ValueError("Complete the approved source, byte budget and provenance fields")
    if spec.get("expected_sha256") is not None and not re.fullmatch(r"[0-9a-f]{64}", spec["expected_sha256"]):
        raise ValueError("Invalid immutable payload SHA256")
    if spec.get("product") not in ("GPSxNAV", "FAST_MOD", "TLE", "ancillary"):
        raise ValueError("Specify a supported product for payload validation")


def receive(spec, path, guard, deadline, receipt):
    request = Request(spec["url"], headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"})
    opener = build_opener(NoRedirect())
    with opener.open(request, timeout=min(15, spec["max_duration_s"])) as response:
        receipt["response_headers"] = list(response.headers.raw_items())
        declared = response.headers.get("Content-Length")
        if (response.status != 200 or response.headers.get("Content-Encoding", "identity") != "identity"
                or (declared is not None and not 0 < int(declared) <= spec["max_bytes"])):
            raise ValueError("Unexpected HTTP status, encoding or advertised size")
        length = 0
        transfer_hash = hashlib.sha256()
        with path.open("xb") as output:
            while True:
                guard.check()
                if time.monotonic_ns() >= deadline:
                    raise ValueError("Transfer exceeded elapsed-time budget")
                chunk = response.read1(min(65536, spec["max_bytes"] - length + 1))
                if not chunk:
                    break
                length += len(chunk)
                if length > spec["max_bytes"]:
                    raise ValueError("Transfer exceeded byte budget")
                output.write(chunk)
                transfer_hash.update(chunk)
        if length == 0 or (declared is not None and length != int(declared)):
            raise ValueError("Incomplete HTTP payload")
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)
    receipt.update(bytes=length, sha256=digest.hexdigest())
    if receipt["sha256"] != transfer_hash.hexdigest() or (
        spec.get("expected_sha256") is not None and receipt["sha256"] != spec["expected_sha256"]
    ):
        raise ValueError("Closed payload SHA256 differs from transfer or approved identity")
    receipt["product_validation"] = verify_payload(spec, path)


def verify_payload(spec, path):
    product = spec["product"]
    if product == "TLE":
        from importlib.metadata import version
        from orbit.sgp4_baseline import parse_tle

        lines = path.read_text(encoding="ascii").splitlines()
        if len(lines) not in (2, 3):
            raise ValueError("Expected a single two-line TLE with optional title")
        tle = parse_tle(*lines[-2:])
        return dict(norad=39452, tle_epoch_utc=tle.epoch.utc.isot, sgp4_version=version("sgp4"))
    if product == "ancillary":
        return dict(status="TRANSPORT_INTEGRITY_ONLY")

    from astropy.time import Time
    from evaluation.sp3_reader import read_sp3
    from orbit.frames import configure_time_data, gps_calendar_to_time

    stem = Path(spec["filename"]).stem
    with ZipFile(path) as archive, TemporaryDirectory(dir=path.parent) as scratch:
        members = archive.infolist()
        if (len(members) != 2 or sum(item.file_size for item in members) > 64 * 1024**2
                or archive.testzip() is not None):
            raise ValueError("FAST ZIP failed member count, size or CRC verification")
        names = {Path(member.filename).suffix.lower(): member.filename for member in members}
        if set(names) != {".hdr", ".sp3"} or any(
            Path(name).name != name or Path(name).stem != stem for name in names.values()
        ):
            raise ValueError("Unexpected FAST member identity")
        hdr = ElementTree.fromstring(archive.read(names[".hdr"]))
        sp3_path = Path(scratch) / names[".sp3"]
        sp3_path.write_bytes(archive.read(names[".sp3"]))
        sp3 = read_sp3(sp3_path)
        configure_time_data()
        start, end = gps_calendar_to_time([sp3.epochs[0], sp3.epochs[-1]])
        family = "GPSANAV_1B" if product == "GPSxNAV" else "MODA_SC_1B"
        if (sp3.satellite_id, sp3.time_system, sp3.interval_s, hdr.findtext(".//File_Version"),
            hdr.findtext(".//File_Type")) != ("L47", "GPS", 1.0, spec["version"], family):
            raise ValueError("Unexpected FAST satellite, time system, cadence, product or version")
        for epoch, key, manifest_key in ((start, "Validity_Start", "valid_start_utc"),
                                          (end, "Validity_Stop", "valid_end_utc")):
            expected = Time(hdr.findtext(f".//{key}").removeprefix("UTC="), scale="utc")
            manifest_time = Time(datetime.fromisoformat(spec[manifest_key].replace("Z", "+00:00")), scale="utc")
            if abs((epoch - expected).sec) > 1e-6 or abs((epoch - manifest_time).sec) > 1e-6:
                raise ValueError("FAST native GPS time differs from HDR or approved coverage")
        return dict(native_pv_epochs=len(sp3.epochs), native_start_utc=start.utc.isot,
                    native_end_utc=end.utc.isot, frame_label=sp3.frame, reference_point=None,
                    units=["km", "dm/s"], members=[
                        dict(name=m.filename, bytes=m.file_size, crc32=f"{m.CRC:08x}",
                             sha256=hashlib.sha256(archive.read(m)).hexdigest()) for m in members])


def collect(spec, destination):
    validate_policy(spec)
    path = destination / (spec["filename"] + ".quarantine")
    outfile = destination / (spec["filename"] + ".receipt.json")
    if path.exists() or outfile.exists() or path.is_symlink() or outfile.is_symlink():
        raise ValueError("Prior receipt or payload exists")
    receipt = dict(status="QUARANTINED", filename=spec["filename"], availability=None,
                   authorization_reference=spec["authorization_reference"], source_url=spec["url"],
                   version=spec["version"], official_issue_utc=spec["issue_utc"],
                   valid_start_utc=spec["valid_start_utc"], valid_end_utc=spec["valid_end_utc"],
                   product_admitted=False)
    guard = None
    try:
        def epoch(field):
            result = datetime.fromisoformat(spec[field].replace("Z", "+00:00"))
            if result.utcoffset() is None:
                raise ValueError("Product metadata needs explicit timezones")
            return result.astimezone(timezone.utc)

        issue = epoch("issue_utc") if spec["issue_utc"] is not None else None
        valid_start, valid_end = epoch("valid_start_utc"), epoch("valid_end_utc")
        if valid_start >= valid_end:
            raise ValueError("Invalid product validity interval")
        guard = ClockStepGuard(spec["max_duration_s"])
        clock = (spec["approved_sources"], spec["max_age_s"], spec["max_error_s"])
        started = stamp()
        before = receipt["clock_before"] = {}
        before["chronyc_version"] = chronyc("-v").strip()
        snapshot(*clock, before)
        guard.check()
        request_start = receipt["request_start"] = stamp()
        if issue is not None and issue > as_utc(request_start) + timedelta(seconds=before["clock_uncertainty_s"]):
            raise ValueError("Product issue time is beyond the request clock bound")
        deadline = started["monotonic_ns"] + int(spec["max_duration_s"] * 1e9)
        receive(spec, path, guard, deadline, receipt)
        complete = receipt["verified_payload_complete"] = stamp()
        after = receipt["clock_after"] = {}
        after["chronyc_version"] = chronyc("-v").strip()
        snapshot(*clock, after)
        ended = stamp()
        guard.check()
        bound = transaction_bound(before, after, started, ended, spec)
        clock_receipt = dict(before=before, after=after, started=started, ended=ended, policy={
            key: spec[key] for key in ("max_duration_s", "max_error_s", "max_age_s",
                                       "approved_max_utc_drift_ppm", "clock_jump_tolerance_s")})
        receipt["clock_evidence"] = clock_receipt
        receipt["transfer_elapsed_ns"] = complete["monotonic_ns"] - request_start["monotonic_ns"]
        receipt["availability"] = input_receipt(
            issue_utc=issue, request_start_utc=as_utc(request_start), received_utc=as_utc(complete),
            clock_uncertainty_s=bound, clock_source=before["reference_name"],
            clock_receipt_sha256=hashlib.sha256(json.dumps(clock_receipt, sort_keys=True).encode()).hexdigest(),
            payload_sha256=receipt["sha256"], version=spec["version"], valid_start_utc=valid_start,
            valid_end_utc=valid_end, response_headers=receipt["response_headers"])
        receipt["status"] = "RECEIVED_WITH_CLOCK_EVIDENCE_PENDING_PRODUCT_ADMISSION"
    except (ValueError, OSError, BadZipFile, ElementTree.ParseError, KeyError, AttributeError, subprocess.TimeoutExpired) as error:
        receipt["reason"] = str(error)
    finally:
        if guard is not None:
            guard.close()
        dump(outfile, receipt)
    return receipt


def select_fast_pair(nav_catalog, mod_catalog, archived_names):
    """Pick the newest shared start and end, without falling back to older archives."""
    pattern = r"_(\d{8}T\d{6})_(\d{8}T\d{6})_(\d{4})\.ZIP$"
    indexes = []
    for catalog, family in ((nav_catalog, "SW_FAST_GPSANAV_1B_"),
                             (mod_catalog, "SW_FAST_MODA_SC_1B_")):
        if not catalog.get("success") or catalog.get("more"):
            raise ValueError("Incomplete ESA catalogue")
        index = {}
        for row in catalog["results"]:
            name = row["name"]
            match = re.search(pattern, name)
            if row["is_dir"] or not name.startswith(family) or not match:
                continue
            key = match.group(1, 2)
            prior = index.get(key)
            if prior is None or name > prior["name"]:
                index[key] = row
        indexes.append(index)
    common = indexes[0].keys() & indexes[1].keys()
    if not common:
        raise ValueError("No common native FAST window")
    key = max(common, key=lambda window: (window[1], window[0]))
    pair = {product: index[key] for product, index in zip(("GPSxNAV", "FAST_MOD"), indexes)}
    if any(row["name"] in archived_names for row in pair.values()):
        raise ValueError("Latest common window already contains a V108 archive")
    if any(not 0 < row["size"] <= 12 * 1024**2 for row in pair.values()):
        raise ValueError("Latest common window exceeds FAST byte budget")
    return pair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approved_manifest", type=Path, nargs="?")
    parser.add_argument("--select-fast", type=Path, nargs=2, metavar=("NAV_JSON", "MOD_JSON"))
    args = parser.parse_args()
    if bool(args.approved_manifest) == bool(args.select_fast):
        parser.error("Supply either an approved input manifest or two offline ESA catalogues")
    archived = (ROOT / "experiments/swarm_operational_initial_state_v108/native_fast_product_receipts.json").read_text()
    if args.select_fast:
        paths = [path.resolve(strict=True) for path in args.select_fast]
        if not all(path.is_relative_to(ROOT) for path in paths):
            parser.error("Keep catalogue inputs within the project root")
        names = set(re.findall(r'"(SW_FAST_[A-Za-z0-9_.-]+\.ZIP)"', archived))
        print(json.dumps(select_fast_pair(*(json.loads(path.read_text()) for path in paths), names), indent=2))
        return 0
    manifest = args.approved_manifest.resolve(strict=True)
    if not manifest.is_relative_to(ROOT) or RAW.resolve() != RAW:
        parser.error("Keep input and output paths within the project root")
    spec = json.loads(manifest.read_text())
    validate_policy(spec)
    if spec["filename"] in archived or (spec.get("expected_sha256") and spec["expected_sha256"] in archived):
        parser.error("The approved digest already belongs to a V108 FAST archive")
    RAW.mkdir(exist_ok=True)
    receipt = collect(spec, RAW)
    print(receipt["status"])
    return 0 if receipt["availability"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
