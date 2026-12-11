"""Read-only Linux clock preflight. Emit JSON on stdout; never contact a TSA."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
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


def selected_sources(raw):
    return [row for row in csv.reader(raw.splitlines()) if len(row) > 6 and row[1] in ("*", "+")]


def assess(tracking, before_sources, after_sources, before, after, approved, max_age, max_error):
    """Return a conditional bound only for an explicitly approved source and budget."""
    if before["kernel_adjtimex_state"] != 0 or after["kernel_adjtimex_state"] != 0:
        raise ValueError("Kernel reports a non-normal synchronization state")
    initial, final = map(selected_sources, (before_sources, after_sources))
    identities = lambda rows: sorted((r[0], r[1], r[2]) for r in rows)
    if not final or identities(initial) != identities(final):
        raise ValueError("Chrony synchronization sources missing or changed")
    if any(r[2] not in approved for r in final):
        raise ValueError("Chrony is using a source without explicit approval")
    if sum(r[1] == "*" for r in final) != 1:
        raise ValueError("Expected one selected synchronization reference")
    row, = csv.reader(tracking.splitlines())
    if len(row) != 13:
        raise ValueError("Unexpected chronyc tracking format")
    ref, stratum, ref_time, offset, last_offset, rms, frequency, residual, skew, delay, dispersion, interval, leap = row
    age = datetime.fromisoformat(after["utc"]).timestamp() - float(ref_time)
    source_ages = [float(r[6]) for r in final]
    numeric = [float(x) for x in (offset, last_offset, rms, frequency, residual, skew, delay, dispersion, interval)]
    if (not all(math.isfinite(x) for x in [age, *source_ages, *numeric])
            or any(x < 0 or x > max_age for x in [age, *source_ages])
            or not 1 <= int(stratum) < 16 or leap != "Normal"
            or any(int(r[5], 8) == 0 for r in final)):
        raise ValueError("Stale, unreachable or unsynchronized Chrony tracking")
    offset, last_offset, rms, frequency, residual, skew, delay, dispersion, interval = numeric
    if min(rms, skew, delay, dispersion, interval) < 0:
        raise ValueError("Invalid Chrony uncertainty terms")
    bound = abs(offset) + dispersion + delay / 2
    if not 0 < bound <= max_error:
        raise ValueError("Chrony estimate exceeds budget or has no positive uncertainty")
    return dict(reference_id=ref, stratum=int(stratum), reference_utc=datetime.fromtimestamp(float(ref_time), timezone.utc).isoformat(),
                reference_age_s=age, source_ages_s=source_ages, system_offset_s=offset,
                last_offset_s=last_offset, rms_offset_s=rms, frequency_ppm=frequency,
                residual_ppm=residual, skew_ppm=skew, root_delay_s=delay,
                root_dispersion_s=dispersion, update_interval_s=interval, leap_status=leap,
                clock_uncertainty_s=bound)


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
        if not sys.platform.startswith("linux"):
            raise ValueError("The preflight requires Linux")
        receipt["before_kernel"] = clock_status()
        for key, cmd in (("before_sources", "sources"), ("tracking", "tracking"), ("after_sources", "sources")):
            receipt[key] = chronyc(cmd)
        receipt["after_kernel"] = clock_status()
        if not args.approved_source:
            raise ValueError("No explicitly approved source supplied")
        details = assess(receipt["tracking"], receipt["before_sources"], receipt["after_sources"],
                         receipt["before_kernel"], receipt["after_kernel"], args.approved_source,
                         args.max_age_s, args.max_error_s)
        receipt.update(details, status="PASS_PREFLIGHT")
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        receipt["reason"] = str(error)
    receipt["elapsed_s"] = time.monotonic() - started
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False)
    receipt["canonical_payload_sha256"] = hashlib.sha256(payload.encode()).hexdigest()
    print(json.dumps(receipt, indent=2, allow_nan=False))
    return 0 if receipt["status"] == "PASS_PREFLIGHT" else 2


if __name__ == "__main__":
    raise SystemExit(main())
