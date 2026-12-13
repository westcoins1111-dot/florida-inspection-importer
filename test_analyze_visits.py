import csv
import tempfile
import unittest
from pathlib import Path

from analyze_visits import analyze


class CallbackAnalysisTests(unittest.TestCase):
    fields = ("County Name", "Inspection Number", "Inspection Visit ID",
              "Visit Number", "Inspection Date")

    def analyze_rows(self, rows, fields=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.csv"
            with path.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(self.fields if fields is None else fields)
                writer.writerows(rows)
            return analyze(path)

    def test_callbacks_include_visits_whose_initial_is_outside_the_extract(self):
        first = ("A", "01", "100", "1", "07/01/2026")
        rows = [first, first, ("A", "01", "101", "2", "07/02/2026"),
                ("A", "02", "102", "1", "07/04/2026"),
                ("B", "03", "103", "3", "07/03/2026")]
        report = self.analyze_rows(rows)
        self.assertEqual(report["district"], {
            "visits": 4, "inspections": 3, "initial_visits": 2,
            "callback_visits": 2, "callback_share_pct": 50.0,
            "inspections_without_initial_in_extract": 1,
        })
        self.assertEqual(report["counties"]["A"]["callback_share_pct"], 33.33)
        self.assertEqual(report["counties"]["B"]["callback_share_pct"], 100.0)
        self.assertEqual(report["first_visit_date"], "2026-07-01")
        self.assertEqual(report["last_visit_date"], "2026-07-04")

    def test_ambiguous_observations_are_rejected(self):
        first = ("A", "01", "100", "1", "07/01/2026")
        for extra in [
            ("A", "01", "100", "2", "07/01/2026"),  # same ID, different visit
            ("A", "01", "101", "1", "07/01/2026"),  # same sequence, different ID
            ("B", "01", "101", "2", "07/02/2026"),  # same inspection, two counties
        ]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.analyze_rows([first, extra])

    def test_incomplete_or_invalid_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            self.analyze_rows([], fields=["County Name"])
        with self.assertRaisesRegex(ValueError, "no inspection visits"):
            self.analyze_rows([])
        for number in ["", "0", "-1", "first"]:
            with self.subTest(number=number), self.assertRaises(ValueError):
                self.analyze_rows([("A", "01", "0100", number, "07/01/2026")])


if __name__ == "__main__":
    unittest.main()
