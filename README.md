# Florida restaurant inspections and callback visits

How much of the inspection work recorded in Florida’s District 1 involved a return visit? Of the 11,512 visits in the July 1 through December 12, 2026 extract, **1,934 were callbacks (16.80%)**. Counting only the visits beyond one per inspection would miss 248 callbacks. This matters when estimating how many field visits inspectors made.

## County results

| Area | Distinct inspections | Initial visits | Callback visits | All visits | Callback share of visits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dade | 9,101 | 8,873 | 1,808 | 10,681 | 16.93% |
| Monroe | 725 | 705 | 126 | 831 | 15.16% |
| **District 1** | **9,826** | **9,578** | **1,934** | **11,512** | **16.80%** |

Florida’s Department of Business and Professional Regulation (DBPR) assigns an inspection number to the inspection and a visit ID to each visit. Its visit number distinguishes the initial visit (1) from subsequent callbacks (2 and higher). The analysis counts distinct visit IDs and divides callback visits by all observed visits in each area. [DBPR file layout and definitions](https://www2.myfloridalicense.com/hotels-restaurants/public-records/)

Subtracting 9,826 inspections from 11,512 visits gives 1,686. That calculation assumes every inspection’s first visit appears in the extract. For 228 inspections in Dade and 20 in Monroe, the file contains a callback and no initial visit. The visit number still identifies those callbacks. These figures describe a partial fiscal year and measure visits. Comparing restaurant safety or staff hours would require other data. [Machine-readable county and district results](district1-summary.json)

## Reproduce the analysis

Download the [District 1 inspection CSV](https://www2.myfloridalicense.com/sto/file_download/extracts/1fdinspi.csv) as `1fdinspi.csv`. From the repository directory, run the following commands with Python 3.12. The tools use the standard library.

```sh
python -m unittest -v
python analyze_visits.py 1fdinspi.csv
```

[The analysis](analyze_visits.py) prints JSON with the county totals, date range and source file’s SHA-256 digest. The digest for the results above is `6d3c3db51de5700830155fb6d52a1c1ccdab6e40ce7cd0152299036e9471e322`. DBPR refreshes its download. A different digest identifies a different file, and the results may change. The analysis counts repeated copies of a visit once when their analysis fields agree. Conflicting copies, ambiguous visit sequences and inspections assigned to multiple counties raise an error.

## Import recurring releases into SQLite

```sh
python import_visits.py 1fdinspi.csv visits.db
```

[The importer](import_visits.py) uses the inspection visit ID to distinguish new visits from corrections. On this extract, the first import inserted 11,512 visits and a second import of the same file changed zero rows. The [import tests](test_import_visits.py) exercise replays, corrections and malformed batches. The [analysis tests](test_analyze_visits.py) use synthetic visits to check county totals, missing initial visits, duplicate records and invalid input.
