"""Origin-frozen MSIS driver timeline. No online fetch, extrapolation or value conversion."""
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import re
from types import MappingProxyType

from atmosphere.trusted_intake import availability_upper_bound

from atmosphere.msis_density_provider import MsisDrivers, _dt

DAY = timedelta(days=1)
BIN = timedelta(hours=3)
DURATION = {"Fobs": DAY, "Ap": DAY, "ap": BIN}
CONVENTION = {"Fobs": "OBSERVED_DISTANCE_SFU", "Ap": "PLANETARY_DAILY_AP",
              "ap": "PLANETARY_3H_AP"}


def utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("An explicit timezone is required")
    return value.astimezone(timezone.utc)


def bucket(value, kind):
    step = 3 if kind == "ap" else 24
    return value.replace(hour=value.hour//step*step, minute=0, second=0, microsecond=0)


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class DriverRecord:
    kind: str
    convention: str
    start: datetime
    end: datetime
    value: float
    category: str
    issued: datetime
    received: datetime
    source: str
    version: str
    sha256: str
    clock_uncertainty_s: float | None = None
    clock_source: str | None = None
    clock_receipt_sha256: str | None = None

    def __post_init__(self):
        for field in ("start","end","issued","received"):
            object.__setattr__(self,field,utc(getattr(self,field)))
        if self.kind not in DURATION or self.convention!=CONVENTION[self.kind]:
            raise ValueError("Incompatible MSIS driver or quantity convention")
        if self.start!=bucket(self.start,self.kind) or self.end-self.start!=DURATION[self.kind]:
            raise ValueError("Driver validity interval is not a complete native bucket")
        if not math.isfinite(self.value) or self.value<0 or (self.kind=="Fobs" and self.value==0):
            raise ValueError("Missing or invalid driver value")
        if self.category not in ("OBSERVED","OFFICIAL_FORECAST") or self.issued>self.received:
            raise ValueError("Invalid driver source type or chronology")
        if self.category=="OBSERVED" and self.issued<self.end:
            raise ValueError("Observation release precedes full bucket completion")
        if self.category=="OFFICIAL_FORECAST" and self.issued>self.start:
            raise ValueError("Forecast issue is after the start of its complete bucket")
        if not self.source or not self.version or not re.fullmatch("[0-9a-f]{64}",self.sha256):
            raise ValueError("Missing driver source provenance")

    @property
    def availability_upper_bound(self):
        if not self.clock_source or not re.fullmatch("[0-9a-f]{64}", self.clock_receipt_sha256 or ""):
            return None
        try:
            return availability_upper_bound(self.received, self.clock_uncertainty_s)
        except (TypeError, ValueError, OverflowError):
            return None

    def serialized(self):
        fields = dict(asdict(self), trusted_availability_upper_bound=self.availability_upper_bound)
        return {key: value.isoformat() if isinstance(value, datetime) else value for key, value in fields.items()}


class FrozenOperationalDrivers:
    """Select origin-visible records once and verify every bin through t0+6h.

    The optional earlier start covers state aging. Its estimates use the same
    t0 cutoff and are preparation estimates, not forecasts issued at that start.
    """

    def __init__(self, origin, records, *, earlier_start=None):
        self._origin = utc(origin)
        self._stop = self._origin+timedelta(hours=6)
        self._start = self._origin if earlier_start is None else utc(earlier_start)
        if not self._origin-timedelta(hours=12)<=self._start<=self._origin:
            raise ValueError("State aging outside the registered twelve hours")
        visible={}
        for record in records:
            bound = record.availability_upper_bound
            if bound is None or bound > self._origin:
                continue
            key=(record.kind,record.start)
            priority=(record.category=="OBSERVED",record.issued,record.received)
            existing=visible.get(key)
            if existing and existing[0]==priority and existing[1]!=record:
                raise ValueError(f"Conflicting origin-visible driver records for {key}")
            if existing is None or existing[0]<priority:
                visible[key]=(priority,record)
        timeline={}
        used={}
        missing=set()
        current=bucket(self._start,"ap")
        def find(kind,t):
            key=(kind,bucket(t,kind))
            if key not in visible:
                missing.add(key)
                return None
            record=visible[key][1]
            used[key]=record
            return record.value
        while current<=self._stop:
            solar=[find("Fobs",current+offset*DAY) for offset in range(-40,41)]
            previous=find("Fobs",current-DAY)
            daily=find("Ap",current)
            terms=[find("ap",current-i*BIN) for i in range(20)]
            timeline[current]=(previous,solar,daily,terms)
            current+=BIN
        if missing:
            details=", ".join(f"{k}:{t.isoformat()}" for k,t in sorted(missing)[:8])
            raise ValueError(f"Missing origin-visible MSIS driver slots ({len(missing)}): {details}")
        self._records=tuple(used[key] for key in sorted(used))
        self._sha=digest(self.manifest())
        self._timeline=MappingProxyType({
            t:MsisDrivers(previous,math.fsum(solar)/81,
                (daily,*terms[:4],math.fsum(terms[4:12])/8,math.fsum(terms[12:20])/8),
                f"OPERATIONAL_CAUSAL / SHA256 {self._sha}")
            for t,(previous,solar,daily,terms) in timeline.items()
        })

    @property
    def sha256(self):
        return self._sha

    def manifest(self):
        return dict(protocol="OPERATIONAL_CAUSAL_CENTERED81_BUCKETED",origin=self._origin.isoformat(),
                    start=self._start.isoformat(),stop=self._stop.isoformat(),
                    records=[record.serialized() for record in self._records])

    def at(self, value):
        # pymsis queries use explicit Astropy times; fail closed for timezone-less Python inputs.
        query=utc(value) if isinstance(value,(str,datetime)) else _dt(value)
        if not self._start<=query<=self._stop:
            raise ValueError("MSIS query outside frozen forecast coverage")
        return self._timeline[bucket(query,"ap")]
