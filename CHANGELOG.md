# Changelog

## Unreleased

### Fixed
- An answer that is not valid JSON is now retried like a timeout, up to 5 tries; one such answer stopped the December 2026 release.
- New York bus lane and MTA camera tickets (codes 5, 12, 15, 43 and 90) no longer get a code-table fine they were not charged; their fine is empty when their description names the camera, and MTA camera groups come from that description.
- 41 older Winnipeg code spellings (`P06No Stop`, `01Meter Expired`, `M06-No Stop` and 38 more) now group like their current codes.

### Changed
- Philadelphia is archived: the city removed its table on 2026-12-10. `fetch` and `check-city` point to the `data-2026-11` release, which holds all 9,412,858 tickets; the web page and new monthly releases leave the city out.
- The monthly release goes out when a city fails: that city is left out and named in the release notes and in `missing` in `MANIFEST.json`.
- `parking-tickets cities` lists only cities with a live portal.
- New York `violation_text` is the ticket's own description; the code table's wording fills in only when it is blank.

### Added
- `scripts/spot_check.py` compares a seeded ticket sample with each portal row; `docs/spot-check.md` holds the last result.
- `docs/group-coverage.md`: group coverage on months the groups were not tuned on.

## 0.3.0 - 2026-11-17

### Added
- City: Buffalo NY (2007 on), grouped by its violation text.

## 0.2.0 - 2026-11-17

### Added
- Cities: Washington DC (2009 on) and Syracuse NY (2023 on), read from ArcGIS servers.

### Fixed
- Syracuse's November to March odd/even rule now groups as `street_cleaning`, not `other`.
- DC's first and last dates in `stats` no longer show a day early.
- A call to a city server now stops after 300 s, and ArcGIS busy answers are tried again.

## 0.1.0 - 2026-11-01

First release.

### Added
- Cities: Los Angeles, New York City (fiscal-year datasets, fines from the city's code table), San Francisco, Philadelphia (2012 to 2017), Oakland, Winnipeg and Everett WA.
- `fetch` into a local SQLite cache, with `--out` to CSV, JSON Lines, SQLite or Parquet.
- New York violation text from the city's code table.
- Points outside a city's limits are treated as geocoding errors and left empty.
- 21 shared violation groups in `groups.csv`.
- `stats`, `cities` and `check-city` commands.
- `load()` returns a pandas DataFrame.
- `CITIES.md` built from the city files with live row counts.
- Monthly `data-YYYY-MM` release: Parquet and gzipped CSV per city and year, with `MANIFEST.json`.
