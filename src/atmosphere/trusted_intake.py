"""Conservative UTC arithmetic for input availability receipts."""
from datetime import datetime, timedelta
import math


def availability_upper_bound(received: datetime, uncertainty_s: float) -> datetime:
    if received.utcoffset() is None:
        raise ValueError("An explicit reception timezone is required")
    if isinstance(uncertainty_s, bool) or not math.isfinite(uncertainty_s) or uncertainty_s < 0:
        raise ValueError("A finite, nonnegative clock uncertainty is required")
    # Round outward so a sub-microsecond uncertainty never admits a late input.
    return received + timedelta(microseconds=math.ceil(uncertainty_s * 1_000_000))


def check_origin_margin(origin, availability_bounds):
    """Check all necessary inputs against the registered 60-second origin margin."""
    bounds = tuple(availability_bounds)
    if (origin.utcoffset() is None or not bounds
            or any(bound is None or bound.utcoffset() is None for bound in bounds)):
        raise ValueError("Every necessary input needs a trusted availability upper bound")
    if origin < max(bounds) + timedelta(seconds=60):
        raise ValueError("Origin leaves less than the registered 60-second margin")


def input_receipt(*, issue_utc, request_start_utc, received_utc, clock_uncertainty_s,
                  clock_source, clock_receipt_sha256, payload_sha256, version,
                  valid_start_utc, valid_end_utc, response_headers):
    """Assemble a receipt after external verification of its clock and source evidence."""
    times = (request_start_utc, received_utc, valid_start_utc, valid_end_utc)
    if issue_utc is not None:
        times += (issue_utc,)
    if any(t.utcoffset() is None for t in times):
        raise ValueError("All receipt epochs need explicit timezones")
    if request_start_utc > received_utc or valid_start_utc >= valid_end_utc:
        raise ValueError("Invalid reception chronology or product validity")
    bound = availability_upper_bound(received_utc, clock_uncertainty_s)
    if issue_utc is not None and issue_utc > bound:
        raise ValueError("Product issue time exceeds the reception upper bound")
    if not clock_source or not version or any(
        len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha)
        for sha in (clock_receipt_sha256, payload_sha256)
    ):
        raise ValueError("Missing product or clock provenance")
    return dict(issue_utc=issue_utc.isoformat() if issue_utc is not None else None, request_start_utc=request_start_utc.isoformat(),
                received_utc=received_utc.isoformat(), clock_uncertainty_s=clock_uncertainty_s,
                clock_source=clock_source, clock_receipt_sha256=clock_receipt_sha256,
                trusted_availability_upper_bound=bound.isoformat(), payload_sha256=payload_sha256,
                version=version, valid_start_utc=valid_start_utc.isoformat(),
                valid_end_utc=valid_end_utc.isoformat(), response_headers=list(response_headers))
