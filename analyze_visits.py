"""Measure callback workload in one Florida DBPR inspection extract."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from io import BytesIO, TextIOWrapper
from pathlib import Path


def summarize(groups):
    """Each group is the set of observed visit numbers for one inspection."""
    inspections = len(groups)
    visits = sum(len(numbers) for numbers in groups)
    initials = sum(1 in numbers for numbers in groups)
    callbacks = visits - initials
    return {
        "visits": visits,
        "inspections": inspections,
        "initial_visits": initials,
        "callback_visits": callbacks,
        "callback_share_pct": round(100 * callbacks / visits, 2),
        "inspections_without_initial_in_extract": inspections - initials,
    }


def analyze(source: Path) -> dict:
    raw = source.read_bytes()
    seen_visits = {}
    counties = {}
    sequences = defaultdict(set)
    dates = set()
    fields = ("County Name", "Inspection Number", "Inspection Visit ID",
              "Visit Number", "Inspection Date")
    with TextIOWrapper(BytesIO(raw), encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        reader.fieldnames = [name.strip() for name in reader.fieldnames or []]
        missing = set(fields).difference(reader.fieldnames)
        if missing:
            raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
        for row in reader:
            county, inspection, visit_id, number, date_text = (
                (row[field] or "").strip() for field in fields
            )
            if not county or not all(s.isascii() and s.isdigit()
                                     for s in (inspection, visit_id, number)):
                raise ValueError(f"Invalid county, identifier or visit number on line {reader.line_num}")
            sequence = int(number)
            if sequence < 1:
                raise ValueError(f"Visit numbers start at 1 on line {reader.line_num}")
            date = datetime.strptime(date_text, "%m/%d/%Y").date()
            observation = (county, inspection, sequence, date)
            if visit_id in seen_visits:
                if seen_visits[visit_id] != observation:
                    raise ValueError(f"Conflicting records for visit {visit_id}")
                continue
            if counties.setdefault(inspection, county) != county:
                raise ValueError(f"Inspection {inspection} spans multiple counties")
            if sequence in sequences[inspection]:
                raise ValueError(f"Multiple IDs for inspection {inspection}, visit {sequence}")
            seen_visits[visit_id] = observation
            sequences[inspection].add(sequence)
            dates.add(date)
    if not seen_visits:
        raise ValueError("Source contains no inspection visits")

    by_county = defaultdict(list)
    for inspection, numbers in sequences.items():
        by_county[counties[inspection]].append(numbers)
    return {
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "first_visit_date": min(dates).isoformat(),
        "last_visit_date": max(dates).isoformat(),
        "district": summarize(sequences.values()),
        "counties": {county: summarize(by_county[county]) for county in sorted(by_county)},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.source), indent=2))
