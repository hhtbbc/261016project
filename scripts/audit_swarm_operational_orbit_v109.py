"""Offline NOAA conversion and IERS coverage diagnostics for V109."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import math
from pathlib import Path
import re
import sys


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def ap_table(html):
    parser = _Text()
    parser.feed(html)
    rows = re.findall(r"\bap\s*=\s*((?:\d+\s+)+\d+)", " ".join(parser.parts))
    first, second = (tuple(map(int, row.split())) for row in rows)
    if len(first) != 14 or len(second) != 14 or first[0] != 0 or second[-1] != 400:
        raise ValueError("Unexpected NOAA planetary ap table")
    return dict(zip((f"{thirds / 3:.2f}" for thirds in range(28)), first + second))


def forecast_ap(text, lookup):
    issued = re.search(r"^:Issued: (.+) UTC$", text, re.M)
    span = re.search(r"^NOAA Kp index breakdown (\w{3} +\d+)-(\w{3} +\d+) (\d{4})$", text, re.M)
    if not issued or not span:
        raise ValueError("Missing NOAA issue or validity header")
    issue = datetime.strptime(issued[1], "%Y %b %d %H%M").replace(tzinfo=timezone.utc)
    first, last = (
        datetime.strptime(f"{span[3]} {span[i]}", "%Y %b %d").replace(tzinfo=timezone.utc)
        for i in (1, 2)
    )
    if first > last:
        first = first.replace(year=first.year - 1)
    if last - first != timedelta(days=2):
        raise ValueError("Expected three consecutive UTC days")
    dates = [first + timedelta(days=i) for i in range(3)]
    body = text[span.end():].split("Rationale:", 1)[0]
    columns = re.findall(r"([A-Z][a-z]{2}) +(\d{1,2})", body)
    if columns != [(d.strftime("%b"), str(d.day).zfill(len(token)))
                   for d, (_, token) in zip(dates, columns)] or len(columns) != 3:
        raise ValueError("Unexpected NOAA column dates")
    rows = re.findall(r"^(\d{2})-(\d{2})UT +([^\n]+)$", body, re.M)
    if len(rows) != 8:
        raise ValueError("Incomplete NOAA day")
    result = []
    for hour, (start, stop, values) in zip(range(0, 24, 3), rows):
        if (int(start), int(stop)) != (hour, (hour + 3) % 24):
            raise ValueError("Misaligned NOAA bucket")
        tokens = values.split()
        if len(tokens) != 3 or any(token not in lookup for token in tokens):
            raise ValueError("Kp outside the rounded official thirds")
        for date, token in zip(dates, tokens):
            begin = date + timedelta(hours=hour)
            result.append(dict(issue_utc=issue.isoformat(), start_utc=begin.isoformat(),
                               end_utc=(begin + timedelta(hours=3)).isoformat(),
                               kp=token, ap=lookup[token], complete_bucket_after_issue=begin >= issue,
                               operationally_admitted=False))
    return sorted(result, key=lambda row: row["start_utc"])


def eop_coverage(text, start, end):
    """Check every daily interpolation anchor, retaining missing components."""
    if start.tzinfo != timezone.utc or end.tzinfo != timezone.utc or end < start:
        raise ValueError("Invalid UTC coverage interval")
    day = start.replace(hour=0, minute=0, second=0, microsecond=0)
    stop = end.replace(hour=0, minute=0, second=0, microsecond=0)
    if end > stop:
        stop += timedelta(days=1)
    mjd_epoch = datetime(1858, 11, 17, tzinfo=timezone.utc)
    fields = {"xp_arcsec": (18, 27), "yp_arcsec": (37, 46), "ut1_utc_s": (58, 68),
              "dx_mas": (97, 106), "dy_mas": (116, 125)}
    rows = {}
    for line in text.splitlines():
        try:
            mjd = int(float(line[7:15]))
        except ValueError:
            continue
        if mjd in rows:
            raise ValueError("Duplicate EOP anchor")
        rows[mjd] = line
    result = []
    while day <= stop:
        line = rows.get((day - mjd_epoch).days, "")
        row = {"utc": day.isoformat(), "pm_flag": line[16:17], "ut1_flag": line[57:58],
               "celestial_flag": line[95:96]}
        for name, (left, right) in fields.items():
            value = line[left:right].strip()
            num = float(value) if value else None
            row[name] = num if num is not None and math.isfinite(num) else None
        result.append(row)
        day += timedelta(days=1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forecast", type=Path)
    parser.add_argument("table", type=Path)
    args = parser.parse_args()
    rows = forecast_ap(args.forecast.read_text(), ap_table(args.table.read_text()))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
