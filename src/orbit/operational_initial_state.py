"""Guards for V108 common-origin state receipts; no experimental force changes."""
from dataclasses import dataclass
from datetime import timedelta
import re

import numpy as np

from atmosphere.causal_msis_drivers import digest,utc

GROUPS=("B0","B1","B2","B3")


def valid_sha(value):
    return isinstance(value,str) and re.fullmatch("[0-9a-f]{64}",value) is not None


@dataclass(frozen=True)
class InitialStateReceipt:
    product: str
    asset_sha256: str
    received_utc: str
    request_start_utc: str
    clock_uncertainty_s: float
    native_epoch_utc: str
    state_epoch_utc: str
    state_gcrs_si: tuple
    reference_point: str
    frame_evidence_sha256: str
    preparation_sha256: str


def freeze_initial_states(origin, states, *, config_sha256, driver_sha256):
    """Check each selection at a single cutoff, then hash a canonical manifest.

    The frame evidence must already establish realization and spacecraft point.
    B3 is a receipt for the same TLE/state as B0, not a second initialization.
    """
    cutoff=utc(origin)
    if set(states)!=set(GROUPS) or not all(map(valid_sha,(config_sha256,driver_sha256))):
        raise ValueError("Incomplete group, configuration or driver evidence")
    manifest={}
    for group in GROUPS:
        record=states[group]
        identity={"B0":"TLE","B1":"GPSxNAV","B2":"FAST_MOD","B3":"TLE"}[group]
        if record.product!=identity or not all(map(valid_sha,(record.asset_sha256,
                record.frame_evidence_sha256,record.preparation_sha256))):
            raise ValueError(f"{group}: incomplete asset or frame evidence")
        received=utc(record.received_utc)
        native=utc(record.native_epoch_utc)
        uncertainty=record.clock_uncertainty_s
        if (uncertainty is None or not np.isfinite(uncertainty) or uncertainty<0
            or utc(record.request_start_utc)>received
            or received+timedelta(seconds=float(uncertainty))>cutoff):
            raise ValueError(f"{group}: unverified clock or reception after cutoff")
        if native>cutoff or utc(record.state_epoch_utc)!=cutoff:
            raise ValueError(f"{group}: unaligned initialization epoch")
        if group in ("B1","B2"):
            if cutoff-native>timedelta(hours=12):
                raise ValueError(f"{group}: FAST state exceeds registered age")
            if native>received+timedelta(seconds=float(uncertainty)):
                raise ValueError(f"{group}: FAST native epoch is later than receipt")
        state=np.asarray(record.state_gcrs_si)
        if state.shape!=(6,) or not np.isfinite(state).all() or record.reference_point!="CoM":
            raise ValueError(f"{group}: unresolved reference point or nonfinite P/V")
        manifest[group]=dict(product=identity,asset_sha256=record.asset_sha256,native_epoch_utc=native.isoformat(),
            request_start_utc=utc(record.request_start_utc).isoformat(),received_utc=received.isoformat(),
            clock_uncertainty_s=float(uncertainty),reference_point=record.reference_point,state_frame="GCRS",
            state_gcrs_si=state.tolist(),frame_evidence_sha256=record.frame_evidence_sha256,
            preparation_sha256=record.preparation_sha256)
    if manifest["B0"]!=manifest["B3"]:
        raise ValueError("B3 must use exactly the B0 TLE and its origin identity")
    result=dict(t0_UTC=cutoff.isoformat(),groups=manifest,config_sha256=config_sha256,driver_sha256=driver_sha256)
    return dict(result,freeze_sha256=digest(result))
