from datetime import datetime
from pathlib import Path
import sys

import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_swarm_operational_orbit_v109 import ap_table, eop_coverage, forecast_ap


TABLE = """<pre>ap = 0 2 3 4 5 6 7 9 12 15 18 22 27 32
ap = 39 48 56 67 80 94 111 132 154 179 207 236 300 400</pre>"""


def forecast(value="3.67"):
    return (
        ":Issued: 2026 Dec 31 0030 UTC\n"
        "NOAA Kp index breakdown Dec 31-Jan 02 2027\n"
        "  Dec 31  Jan 1  Jan 2\n"
        + "".join(f"{h:02d}-{(h+3)%24:02d}UT 1.33 1.67 {value}\n" for h in range(0,24,3))
        + "Rationale:\n"
    )


class OperationalAuditTests(unittest.TestCase):
    def test_official_lookup_across_midnight_and_year(self):
        rows = forecast_ap(forecast(), ap_table(TABLE))
        assert len(rows) == 24
        assert rows[7]["end_utc"] == rows[8]["start_utc"] == "2027-01-01T00:00:00+00:00"
        assert [rows[i]["ap"] for i in (0, 8, 16)] == [5, 6, 22]
        assert not rows[0]["complete_bucket_after_issue"]
        assert not any(row["operationally_admitted"] for row in rows)


    def test_rejects_unmapped_kp(self):
        for value in ("3.65", "99.00", "NaN"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "official thirds"):
                forecast_ap(forecast(value), ap_table(TABLE))


    def test_eop_requires_both_anchors_and_does_not_fill_missing(self):
        fields = {7: "61385.00", 16: "P", 18: " 0.094998", 37: " 0.341641",
                  57: "P", 58: "-0.1006674", 95: "P", 97: "    0.429", 116: "    0.148"}
        line = [" "] * 130
        for start, field in fields.items():
            line[start:start + len(field)] = field
        rows = eop_coverage("".join(line), datetime.fromisoformat("2026-12-11T03:00:00+00:00"),
                            datetime.fromisoformat("2026-12-11T12:00:00+00:00"))
        assert rows[0]["dx_mas"] == 0.429
        assert rows[1]["utc"] == "2026-12-12T00:00:00+00:00"
        assert rows[1]["dx_mas"] is None
