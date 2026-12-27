"""A city whose portal dropped its data points to the saved files, without a request."""

import importlib.util
from datetime import date
from pathlib import Path

import pytest
import respx

from parking_tickets import api, cache, cities

ROOT = Path(__file__).parent.parent
RELEASE = "releases/tag/data-2026-11"


@respx.mock
def test_fetch_names_the_release(tmp_path):
    conn = cache.open_cache(tmp_path / "cache.db")
    with pytest.raises(RuntimeError, match=RELEASE):
        api.fetch(conn, "philadelphia", date(2017, 6, 6), date(2017, 6, 6))
    conn.close()


@respx.mock
def test_fetch_still_serves_cached_days(tmp_path):
    conn = cache.open_cache(tmp_path / "cache.db")
    cache.save_day(conn, "philadelphia", "2017-06-06", [], True)
    day = date(2017, 6, 6)
    assert api.fetch(conn, "philadelphia", day, day) == (0, [])
    conn.close()


@respx.mock
def test_check_city_passes_with_the_release(run_cli):
    code, out, _ = run_cli("check-city", "philadelphia")
    assert code == 0 and out.startswith("archived philadelphia") and RELEASE in out


@respx.mock
def test_cities_md_line_matches_the_generator():
    path = ROOT / "scripts" / "build_cities_md.py"
    spec = importlib.util.spec_from_file_location("build_cities_md", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    line = module.city_line("philadelphia", "2026-12-27")
    written = (ROOT / "CITIES.md").read_text()
    assert line in written and written.startswith(module.HEADER)


def test_live_city_has_no_archive():
    assert cities.archive_url(cities.load("la")) is None
