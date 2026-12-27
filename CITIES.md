# Cities

Built by `scripts/build_cities_md.py` from the files in `src/parking_tickets/cities/`.
Rows and dates are counted live on each portal; an archived city keeps its last count
and links to its saved files. Tickets dated in the future are left out;
a few typo dates in the past (such as 1950) remain, so a first date can look too early.

| City | Slug | Rows | First ticket | Last ticket | Source | Last check |
|---|---|---|---|---|---|---|
| Buffalo | `buffalo` | 3,099,733 | 2007-01-01 | 2026-11-14 | [data.buffalony.gov](https://data.buffalony.gov/d/yvvn-sykd) | 2026-11-17 |
| Washington | `dc` | 25,699,271 | 2009-01-01 | 2026-10-31 | [maps2.dcgis.dc.gov](https://opendata.dc.gov/search?q=parking%20violations%20issued) | 2026-11-17 |
| Everett | `everett` | 86,732 | 2019-02-15 | 2026-11-02 | [data.everettwa.gov](https://data.everettwa.gov/d/j78y-rzpy) | 2026-11-05 |
| Los Angeles | `la` | 26,061,430 | 1950-07-15 | 2026-11-03 | [data.lacity.org](https://data.lacity.org/d/4f5p-udkv) | 2026-11-05 |
| New York City | `nyc` | 182,558,303 | 1970-04-13 | 2026-11-05 | [data.cityofnewyork.us](https://data.cityofnewyork.us/browse?q=parking%20violations%20issued) | 2026-11-05 |
| Oakland | `oakland` | 2,830,251 | 2018-01-01 | 2026-07-31 | [data.oaklandca.gov](https://data.oaklandca.gov/d/58em-y96b) | 2026-11-05 |
| Philadelphia | `philadelphia` | 9,412,858 | 2012-01-01 | 2017-12-31 | [archived](https://github.com/ivanvia7/parking-tickets/releases/tag/data-2026-11) | 2026-11-05 |
| San Francisco | `sf` | 24,151,621 | 1951-01-21 | 2026-10-30 | [data.sf.gov](https://data.sf.gov/d/ab4h-6ztd) | 2026-11-05 |
| Syracuse | `syracuse` | 247,875 | 2023-01-01 | 2026-11-13 | [services6.arcgis.com](https://data.syr.gov/datasets/parking-violations-2023-present) | 2026-11-17 |
| Winnipeg | `winnipeg` | 1,905,838 | 2010-02-12 | 2026-10-03 | [data.winnipeg.ca](https://data.winnipeg.ca/d/bhrt-29rb) | 2026-11-05 |
