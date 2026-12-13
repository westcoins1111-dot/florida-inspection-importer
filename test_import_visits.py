import csv
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from import_visits import import_visits


class InspectionImportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "inspections.csv"
        self.database = Path(directory.name) / "visits.db"
        self.initial = [
            ("0012", "12/01/2026", "Dade"),
            ("0034", "12/02/2026", "Monroe"),
        ]

    def run_import(self, rows):
        with self.source.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["Inspection Visit ID", "Inspection Date", "County Name"])
            writer.writerows(rows)
        return import_visits(self.source, self.database)

    def stored_visits(self):
        with closing(sqlite3.connect(self.database)) as connection:
            return connection.execute(
                "SELECT id, date, county FROM visits ORDER BY id"
            ).fetchall()

    def test_imports_distinct_visits_and_preserves_ids(self):
        result = self.run_import(self.initial + [self.initial[0]])
        self.assertEqual(result["rows_inserted_or_changed"], 2)
        self.assertEqual(result["visits_by_county"], {"Dade": 1, "Monroe": 1})
        self.assertEqual(self.stored_visits(), [
            ("0012", "2026-12-01", "Dade"),
            ("0034", "2026-12-02", "Monroe"),
        ])

    def test_replay_changes_no_rows(self):
        first = self.run_import(self.initial)
        replay = self.run_import(self.initial)
        self.assertEqual(first["source_sha256"], replay["source_sha256"])
        self.assertEqual(replay["rows_inserted_or_changed"], 0)

    def test_correction_updates_one_visit(self):
        self.run_import(self.initial)
        result = self.run_import([("0012", "12/03/2026", "Dade")])
        self.assertEqual(result["rows_inserted_or_changed"], 1)
        self.assertEqual(self.stored_visits(), [
            ("0012", "2026-12-03", "Dade"),
            ("0034", "2026-12-02", "Monroe"),
        ])

    def test_invalid_batch_preserves_prior_database(self):
        self.run_import(self.initial)
        before = self.stored_visits()
        new_visit = ("0056", "12/04/2026", "Monroe")
        for reason, invalid in [
            ("malformed date", ("0078", "13/99/2026", "Dade")),
            ("conflicting ID", ("0056", "12/05/2026", "Dade")),
        ]:
            with self.subTest(reason=reason):
                with self.assertRaises(ValueError):
                    self.run_import([new_visit, invalid])
                self.assertEqual(self.stored_visits(), before)


if __name__ == "__main__":
    unittest.main()
