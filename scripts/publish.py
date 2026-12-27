"""Build the monthly data release: Parquet and gzipped CSV per city and year.

plan                          JSON matrix of {city, since, until}, one per city-year
build CITY SINCE UNTIL OUT    fetch the days into a fresh cache, write one file pair per year
manifest OUT PLAN NOTES       delete the files of cities with a missing year, write
                              OUT/MANIFEST.json and the release notes; fail on a
                              file GitHub would refuse. PLAN is a file with plan's JSON
"""

import gzip
import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
from collections.abc import Iterable
from datetime import date, timedelta
from pathlib import Path

import duckdb

from parking_tickets import api, cache, cities, export
from parking_tickets.export import sql_text

# GitHub refuses release files of 2 GiB or more.
MAX_FILE_BYTES = 2 * 1024**3
SUFFIXES = (".parquet", ".csv.gz")


def year_spans(first: date, last: date) -> list[tuple[str, str]]:
    return [
        (max(first, date(y, 1, 1)).isoformat(), min(last, date(y, 12, 31)).isoformat())
        for y in range(first.year, last.year + 1)
    ]


def plan() -> list[dict]:
    yesterday = date.today() - timedelta(days=1)
    jobs = []
    for slug in cities.live_slugs():
        city = cities.load(slug)
        first = date.fromisoformat(city["first_day"])
        last = min(date.fromisoformat(city.get("last_day", "9999-12-31")), yesterday)
        jobs += [
            {"city": slug, "since": since, "until": until}
            for since, until in year_spans(first, last)
        ]
    return jobs


def write_csv_gz(
    conn: sqlite3.Connection, slug: str, since: str, until: str, path: Path
) -> None:
    plain = path.with_suffix("")
    export.export(conn, [slug], since, until, plain)
    with plain.open("rb") as source, gzip.open(path, "wb") as target:
        shutil.copyfileobj(source, target)
    plain.unlink()


def build(slug: str, since: str, until: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        conn = cache.open_cache(Path(tmp) / "cache.db")
        first, last = date.fromisoformat(since), date.fromisoformat(until)
        rows, skipped = api.fetch(conn, slug, first, last)
        print(
            f"{slug} {since}..{until}: {rows} rows, {len(skipped)} unreadable skipped"
        )
        for span_since, span_until in year_spans(first, last):
            stem = out / f"{slug}-{span_since[:4]}"
            export.export(
                conn, [slug], span_since, span_until, stem.with_suffix(".parquet")
            )
            write_csv_gz(
                conn, slug, span_since, span_until, stem.with_suffix(".csv.gz")
            )
        conn.close()


def count_rows(path: Path) -> int:
    # A quoted comma can sit past the sniffer's sample, so the quote is named.
    reader = (
        f"read_parquet({sql_text(path)})"
        if path.suffix == ".parquet"
        else f"read_csv({sql_text(path)}, quote = '\"')"
    )
    return duckdb.execute(f"SELECT count(*) FROM {reader}").fetchall()[0][0]


def file_entry(path: Path) -> dict:
    size = path.stat().st_size
    if size >= MAX_FILE_BYTES:
        raise SystemExit(
            f"{path.name} is {size} bytes; GitHub releases take under 2 GiB"
        )
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    return {
        "file": path.name,
        "rows": count_rows(path),
        "bytes": size,
        "sha256": digest,
    }


def missing_years(out: Path, jobs: list[dict]) -> dict[str, list[str]]:
    """Years per city whose build left no complete file pair."""
    missing: dict[str, list[str]] = {}
    for job in jobs:
        year = job["since"][:4]
        stem = f"{job['city']}-{year}"
        if not all((out / f"{stem}{end}").exists() for end in SUFFIXES):
            missing.setdefault(job["city"], []).append(year)
    return missing


def drop_cities(out: Path, slugs: Iterable[str]) -> None:
    """A city with a hole would read as a year without tickets, so all its files go."""
    for slug in slugs:
        for path in out.glob(f"{slug}-[0-9][0-9][0-9][0-9].*"):
            path.unlink()


def release_notes(missing: dict[str, list[str]]) -> str:
    notes = (
        "Parking tickets per city and year. Row counts and SHA-256 in MANIFEST.json.\n"
    )
    if missing:
        notes += "\nLeft out this month because some years could not be read:\n\n"
        for slug, years in missing.items():
            notes += f"- {cities.load(slug)['name']}: {', '.join(years)}\n"
        notes += "\nLook for them in an earlier release.\n"
    return notes


def manifest(out: Path, missing: dict[str, list[str]]) -> Path:
    files = sorted(p for p in out.iterdir() if p.name.endswith(SUFFIXES))
    if not files:
        raise SystemExit(f"no .parquet or .csv.gz files in {out}")
    entries = [file_entry(p) for p in files]
    path = out / "MANIFEST.json"
    body = {"built": date.today().isoformat(), "missing": missing, "files": entries}
    path.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    command, *args = sys.argv[1:] or ["help"]
    if command == "plan":
        print(json.dumps(plan()))
    elif command == "build" and len(args) == 4:
        build(args[0], args[1], args[2], Path(args[3]))
    elif command == "manifest" and len(args) == 3:
        out, plan_file, notes = (Path(arg) for arg in args)
        missing = missing_years(out, json.loads(plan_file.read_text(encoding="utf-8")))
        drop_cities(out, missing)
        print(f"wrote {manifest(out, missing)}")
        notes.write_text(release_notes(missing), encoding="utf-8")
        for slug, years in missing.items():
            print(f"::warning::{slug} left out, missing {', '.join(years)}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
