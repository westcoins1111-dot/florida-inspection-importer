"""Import visit IDs, dates and counties from a Florida DBPR inspection CSV."""

import argparse
import csv
import hashlib
from io import BytesIO, TextIOWrapper
import json
import sqlite3
from datetime import datetime
from pathlib import Path


def import_visits(source: Path, database: Path) -> dict:
    required = {"Inspection Visit ID", "Inspection Date", "County Name"}
    visits = {}
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    with TextIOWrapper(BytesIO(raw), encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        reader.fieldnames = [name.strip() for name in reader.fieldnames or []]
        if not required.issubset(reader.fieldnames):
            raise ValueError("Missing required visit ID, date or county column")
        for row in reader:
            visit_id = (row["Inspection Visit ID"] or "").strip()
            county = (row["County Name"] or "").strip()
            if not visit_id.isascii() or not visit_id.isdigit() or not county:
                raise ValueError(f"Invalid ID or county on line {reader.line_num}")
            date = datetime.strptime(
                (row["Inspection Date"] or "").strip(), "%m/%d/%Y"
            ).date().isoformat()
            if visit_id in visits and visits[visit_id] != (date, county):
                raise ValueError(f"Conflicting visit {visit_id} on line {reader.line_num}")
            visits[visit_id] = (date, county)
    if not visits:
        raise ValueError("Source contains no inspection visits")

    connection = sqlite3.connect(database)
    try:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS visits "
                "(id TEXT PRIMARY KEY, date TEXT NOT NULL, county TEXT NOT NULL)"
            )
            connection.executemany(
                """INSERT INTO visits (id, date, county) VALUES (?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET date=excluded.date, county=excluded.county
                   WHERE date != excluded.date OR county != excluded.county""",
                ((key, date, county) for key, (date, county) in visits.items()),
            )
            total, earliest, latest = connection.execute(
                "SELECT COUNT(*), MIN(date), MAX(date) FROM visits"
            ).fetchone()
            counties = dict(connection.execute(
                "SELECT county, COUNT(*) FROM visits GROUP BY county ORDER BY county"
            ))
            return {
                "source_sha256": digest,
                "distinct_visits_in_file": len(visits),
                "rows_inserted_or_changed": connection.total_changes,
                "visits_in_database": total,
                "earliest_visit": earliest,
                "latest_visit": latest,
                "visits_by_county": counties,
            }
    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    print(json.dumps(import_visits(args.source, args.database), indent=2))
