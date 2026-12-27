import functools
import os
import sqlite3
import warnings
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from parking_tickets import cache, cities, export
from parking_tickets.portals import PORTALS, socrata
from parking_tickets.schema import COLUMNS, Ticket, to_ticket

if TYPE_CHECKING:
    import pandas

# Portals upload late: on 2026-11-01 LA had 4,741 tickets for 2026-10-30 against
# about 7,300 on a full weekday. Days newer than this are re-read on every fetch.
# Known limit: late NYC tickets still arrive months later; upgrade is `fetch --refresh`.
SETTLE_DAYS = 30


def default_cache_path() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "parking-tickets" / "cache.db"


def days(since: date, until: date) -> Iterator[str]:
    for offset in range((until - since).days + 1):
        yield (since + timedelta(days=offset)).isoformat()


def is_settled(day: str) -> bool:
    return date.fromisoformat(day) <= date.today() - timedelta(days=SETTLE_DAYS)


@functools.cache
def fetch_table(host: str, dataset: str, code_field: str) -> dict[str, dict]:
    return {row[code_field]: row for row in socrata.read(host, dataset, "1=1")}


def load_table(city: dict) -> dict[str, dict] | None:
    """Fine per violation code, for cities that publish fines in a separate table."""
    lookup = city.get("fine_lookup")
    if lookup is None:
        return None
    return fetch_table(lookup["host"], lookup["dataset"], lookup["code_field"])


def parse_rows(
    city: dict, rows: Iterator[dict], table: dict | None, skipped: list[str]
) -> Iterator[Ticket]:
    """One unreadable row is skipped and noted, not allowed to stop the fetch."""
    for row in rows:
        try:
            yield to_ticket(city, row, table)
        except (KeyError, TypeError, ValueError) as error:
            skipped.append(f"{error!r} in {row}")


def fetch_day(city: dict, day: str) -> tuple[list[Ticket], list[str]]:
    """Tickets of one day and the rows that could not be read."""
    rows = PORTALS[city["portal"]].read_day(city, day)
    skipped: list[str] = []
    return list(parse_rows(city, rows, load_table(city), skipped)), skipped


def fetch(
    conn: sqlite3.Connection, slug: str, since: date, until: date
) -> tuple[int, list[str]]:
    """Fetch every day not already cached; returns rows saved and rows skipped."""
    city = cities.load(slug)
    fetched = 0
    skipped: list[str] = []
    todo = [day for day in days(since, until) if not cache.is_fetched(conn, slug, day)]
    archive_url = cities.archive_url(city)
    if todo and archive_url:
        raise RuntimeError(
            f"{slug}: the city no longer publishes this data; download it from {archive_url}"
        )
    # NYC scans its whole table on every call, about 2 minutes a day, so a few
    # days are read at once; SQLite writes stay on this thread.
    pool = ThreadPoolExecutor(city.get("parallel_days", 1))
    try:
        futures = [pool.submit(fetch_day, city, day) for day in todo]
        for day, future in zip(todo, futures, strict=True):
            try:
                tickets, day_skipped = future.result()
            except (RuntimeError, ValueError) as error:
                raise RuntimeError(f"{slug} {day}: {error}") from error
            skipped += day_skipped
            # A day with skipped rows stays open, so a fixed city file can read it again.
            # An empty day stays open too: Oakland publishes about three months late.
            settled = is_settled(day) and not day_skipped and bool(tickets)
            fetched += cache.save_day(conn, slug, day, tickets, settled)
    finally:
        pool.shutdown(cancel_futures=True)
    return fetched, skipped


def import_pandas() -> ModuleType:
    try:
        import pandas
    except ImportError:
        raise ImportError(
            'load() needs pandas: pip install "parking-tickets[pandas]"'
        ) from None
    return pandas


def load(
    city: str,
    since: str | date,
    until: str | date | None = None,
    cache_path: Path | None = None,
) -> "pandas.DataFrame":
    """One city's tickets as a DataFrame; days not cached yet are fetched first."""
    pd = import_pandas()
    first = date.fromisoformat(str(since))
    last = date.fromisoformat(str(until)) if until else date.today() - timedelta(1)
    if first > last:
        raise ValueError(f"since {first} is after until {last}")
    with closing(cache.open_cache(cache_path or default_cache_path())) as conn:
        _, skipped = fetch(conn, city, first, last)
        rows = list(
            export.select_rows(conn, [city], first.isoformat(), last.isoformat())
        )
    if skipped:
        warnings.warn(f"{city}: {len(skipped)} unreadable rows skipped", stacklevel=2)
    return pd.DataFrame.from_records(rows, columns=list(COLUMNS))
