"""Read-only Linux clock preflight. Emit JSON on stdout; never contact a TSA."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import ipaddress
import re
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

from collect_swarm_operational_inputs_v108 import clock_status


def chronyc(command):
    binary = shutil.which("chronyc")
    if binary is None:
        raise ValueError("chronyc unavailable")
    result = subprocess.run([binary, "-n", "-c", command], capture_output=True,
                            text=True, timeout=5, check=False)
    if result.returncode:
        raise ValueError(f"chronyc {command} failed: {result.stderr.strip()}")
    return result.stdout


def source_identity(name):
    try:
        return str(ipaddress.ip_address(name))
    except ValueError:
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name):
            raise ValueError("Invalid Chrony source identity") from None
        return name.rstrip(".").lower()


def selected_sources(raw, max_age):
    result = {}
    for row in csv.reader(raw.splitlines(), strict=True):
        if len(row) != 10 or row[0] not in ("^", "=", "#") or row[1] not in "*+-x~?":
            raise ValueError("Expected the 10-column Chrony sources CSV format")
        mode, state, name, stratum, poll, reach, last_rx, corrected, measured, error = row
        if state not in ("*", "+"):
            continue
        source = source_identity(name)
        numbers = [float(x) for x in (last_rx, corrected, measured, error)]
        if (source in result or not 0 <= int(stratum) < 16 or not -128 <= int(poll) <= 127
                or not re.fullmatch(r"[0-7]{1,3}", reach) or not 0 < int(reach, 8) <= 255
                or not all(map(math.isfinite, numbers)) or not 0 <= numbers[0] <= max_age or numbers[3] < 0):
            raise ValueError("Invalid, stale or unreachable participating Chrony source")
        result[source] = (mode, state, numbers[0])
    if sum(state == "*" for _, state, _ in result.values()) != 1:
        raise ValueError("Expected exactly one selected synchronization reference")
    return result


def check_reference(ref_id, name, source, mode):
    if not re.fullmatch(r"[0-9a-fA-F]{8}", ref_id) or source_identity(name) != source:
        raise ValueError("Tracking reference does not match selected source")
    try:
        ip = ipaddress.ip_address(source)
    except ValueError:
        if mode == "#" and bytes.fromhex(ref_id).rstrip(b"\0").decode("ascii") != name:
            raise ValueError("Tracking refclock ID does not match selected source")
        return
    packed = ip.packed
    if ip.version == 6:
        packed = hashlib.md5(packed, usedforsecurity=False).digest()[:4]
    if packed.hex() != ref_id.lower():
        raise ValueError("Tracking network reference ID does not match selected source")


def assess(tracking, before_sources, after_sources, before, after, approved, max_age, max_error):
    """Return a conditional bound only for an explicitly approved source and budget."""
    if not all(math.isfinite(x) and x > 0 for x in (max_age, max_error)):
        raise ValueError("Invalid Chrony age or error budget")
    if before["kernel_adjtimex_state"] != 0 or after["kernel_adjtimex_state"] != 0:
        raise ValueError("Kernel reports a non-normal synchronization state")
    initial = selected_sources(before_sources, max_age)
    final = selected_sources(after_sources, max_age)
    identities = {source: reading[:2] for source, reading in initial.items()}
    if identities != {source: reading[:2] for source, reading in final.items()}:
        raise ValueError("Chrony synchronization sources changed")
    if not final.keys() <= {source_identity(name) for name in approved}:
        raise ValueError("Chrony is using a source without explicit approval")

    row, = csv.reader(tracking.splitlines(), strict=True)
    if len(row) != 14 or not all(row):
        raise ValueError("Expected the 14-column Chrony tracking CSV format")
    ref, ref_name, stratum, ref_time, *values, leap = row
    source = next(source for source, reading in final.items() if reading[1] == "*")
    check_reference(ref, ref_name, source, final[source][0])
    age = datetime.fromisoformat(after["utc"]).timestamp() - float(ref_time)
    offset, last_offset, rms, frequency, residual, skew, delay, dispersion, interval = map(float, values)
    if (not all(math.isfinite(x) for x in [age, offset, last_offset, rms, frequency, residual,
                                         skew, delay, dispersion, interval])
            or not 0 <= age <= max_age or not 1 <= int(stratum) < 16 or leap != "Normal"):
        raise ValueError("Stale or unsynchronized Chrony tracking")
    if min(rms, skew, delay, dispersion, interval) < 0:
        raise ValueError("Invalid Chrony uncertainty terms")
    bound = abs(offset) + dispersion + delay / 2
    if not 0 < bound <= max_error:
        raise ValueError("Chrony estimate exceeds budget or has no positive uncertainty")
    return dict(reference_id=ref, reference_name=ref_name, participating_sources=identities,
                stratum=int(stratum), reference_utc=datetime.fromtimestamp(float(ref_time), timezone.utc).isoformat(),
                reference_age_s=age, source_ages_s={name: row[2] for name, row in final.items()},
                system_offset_s=offset, last_offset_s=last_offset, rms_offset_s=rms, frequency_ppm=frequency,
                residual_ppm=residual, skew_ppm=skew, root_delay_s=delay,
                root_dispersion_s=dispersion, update_interval_s=interval, leap_status=leap,
                clock_uncertainty_s=bound)


def snapshot(approved, max_age, max_error, receipt=None):
    if not sys.platform.startswith("linux"):
        raise ValueError("The preflight requires Linux")
    if receipt is None:
        receipt = {}
    receipt["before_kernel"] = clock_status()
    for key, cmd in (("before_sources", "sources"), ("tracking", "tracking"), ("after_sources", "sources")):
        receipt[key] = chronyc(cmd)
    receipt["after_kernel"] = clock_status()
    if not approved:
        raise ValueError("No explicitly approved source supplied")
    receipt.update(assess(receipt["tracking"], receipt["before_sources"], receipt["after_sources"],
                          receipt["before_kernel"], receipt["after_kernel"], approved, max_age, max_error))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-source", action="append", default=[],
                        help="Already authorized Chrony source identifier as shown by chronyc -n sources")
    parser.add_argument("--max-age-s", type=float)
    parser.add_argument("--max-error-s", type=float)
    args = parser.parse_args()
    budgets = (args.max_age_s, args.max_error_s)
    if (any(x is not None and (not math.isfinite(x) or x <= 0) for x in budgets)
            or (args.approved_source and None in budgets)):
        parser.error("Approved sources require finite positive age and error budgets")
    started = time.monotonic()
    receipt = dict(status="BLOCKED", clock_uncertainty_s=None, ptp_device_count=len(list(Path("/dev").glob("ptp*"))),
                   max_age_s=args.max_age_s, max_error_s=args.max_error_s, acquisition_authorized=False,
                   scope="CLOCK_PREFLIGHT_ONLY; recheck throughout each actual receipt")
    try:
        receipt["chronyc_version"] = chronyc("-v").strip()
        snapshot(args.approved_source, args.max_age_s, args.max_error_s, receipt)
        receipt["status"] = "PASS_PREFLIGHT"
    except (ValueError, KeyError, OSError, csv.Error, subprocess.TimeoutExpired) as error:
        receipt["reason"] = str(error)
    receipt["elapsed_s"] = time.monotonic() - started
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False)
    receipt["canonical_payload_sha256"] = hashlib.sha256(payload.encode()).hexdigest()
    print(json.dumps(receipt, indent=2, allow_nan=False))
    return 0 if receipt["status"] == "PASS_PREFLIGHT" else 2


if __name__ == "__main__":
    raise SystemExit(main())
