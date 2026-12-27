import tomllib
from importlib.resources import files

CITY_DIR = files("parking_tickets") / "cities"
RELEASES = "https://github.com/ivanvia7/parking-tickets/releases/tag"


def slugs() -> list[str]:
    return sorted(
        p.name.removesuffix(".toml")
        for p in CITY_DIR.iterdir()
        if p.name.endswith(".toml")
    )


def live_slugs() -> list[str]:
    """Cities whose portal still publishes the tickets."""
    return [slug for slug in slugs() if "archive" not in load(slug)]


def archive_url(city: dict) -> str | None:
    """Release page with an archived city's files, None for a live city."""
    archive = city.get("archive")
    return f"{RELEASES}/{archive['release']}" if archive else None


def load(slug: str) -> dict:
    path = CITY_DIR / f"{slug}.toml"
    if not path.is_file():
        raise ValueError(f"unknown city {slug!r}; known: {', '.join(slugs())}")
    return tomllib.loads(path.read_text(encoding="utf-8"))
