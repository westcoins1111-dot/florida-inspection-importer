# Florida inspection data import

This Python sample takes a Florida restaurant-inspection CSV and stores each inspection visit's ID, date and county in SQLite. One inspection can have several visits. Using the state's visit ID preserves those repeat visits and lets a later file correct an existing entry. [Florida DBPR public records](https://www2.myfloridalicense.com/hotels-restaurants/public-records/)

## Reproduce the sample

Download the [District 1 inspection file](https://www2.myfloridalicense.com/sto/file_download/extracts/1fdinspi.csv) as `1fdinspi.csv`. Run the command twice against the same database with Python 3.12. The state refreshes the download, so record counts can change.

```
python import_visits.py 1fdinspi.csv visits.db
```

To run the offline checks with synthetic data, run `python -m unittest -v test_import_visits` in this directory. The tests use only the Python standard library and create a temporary database for each case.

## Verified December 13, 2026

| Check | Result |
| --- | --- |
| First import | 11,512 visits from July 1 through December 12 |
| County totals | Dade 10,681 and Monroe 831 |
| Repeat import of the same file | 0 rows inserted or changed |
| Simulated correction to an existing visit | Exactly 1 row updated |
| File with a malformed date or conflicting records for one ID | Each file rejected in full, including valid preceding rows |

The command prints a SHA-256 digest for the input. The verified snapshot's digest was `6d3c3db51de5700830155fb6d52a1c1ccdab6e40ce7cd0152299036e9471e322`.
