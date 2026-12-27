import threading
import time
from importlib.metadata import version
from typing import Any
from urllib.parse import urlsplit

import httpx

USER_AGENT = (
    f"parking-tickets/{version('parking-tickets')}"
    " (+https://github.com/ivanvia7/parking-tickets)"
)
MIN_GAP_SECONDS = 1.0
RETRY_STATUSES = {429, 500, 502, 503, 504}
# The monthly release reads every year of every city; a few slow answers in
# about 3 million calls are normal, so a call gets 5 tries over about 50 seconds.
ATTEMPTS = 5
RETRY_SECONDS = 5.0
MAX_RETRY_SECONDS = 60.0
# The read timeout counts one silent gap, so a server that drips bytes never trips it;
# this caps the whole answer.
CALL_SECONDS = 300.0

# IPv4 only: an IPv6 fallback on some networks hides the real connect error.
CLIENT = httpx.Client(
    headers={"User-Agent": USER_AGENT},
    # NYC answered some 2014 days only after more than 60 seconds.
    timeout=120,
    follow_redirects=True,
    transport=httpx.HTTPTransport(local_address="0.0.0.0"),
)
_last_call: dict[str, float] = {}
# Days read on parallel threads still start their calls 1 second apart per host.
_turn_lock = threading.Lock()


def wait_turn(host: str) -> None:
    with _turn_lock:
        gap = time.monotonic() - _last_call.get(host, 0.0)
        if gap < MIN_GAP_SECONDS:
            time.sleep(MIN_GAP_SECONDS - gap)
        _last_call[host] = time.monotonic()


def is_busy(response: httpx.Response) -> bool:
    """Carto answers 400 query_wait_timeout when its query queue is full."""
    if response.status_code in RETRY_STATUSES:
        return True
    return response.status_code == 400 and "query_wait_timeout" in response.text


def retry_delay(response: httpx.Response, attempt: int) -> float:
    after = response.headers.get("Retry-After", "")
    wait = float(after) if after.isdigit() else RETRY_SECONDS * attempt
    return min(wait, MAX_RETRY_SECONDS)


def get(url: str, params: dict[str, str], headers: dict[str, str]) -> httpx.Response:
    deadline = time.monotonic() + CALL_SECONDS
    with CLIENT.stream("GET", url, params=params, headers=headers) as response:
        chunks = []
        for chunk in response.iter_bytes():
            if time.monotonic() > deadline:
                raise httpx.ReadTimeout(f"no full answer in {CALL_SECONDS:.0f} s")
            chunks.append(chunk)
    # iter_bytes already undid gzip, so the copy must not claim it again.
    headers = {
        k: v for k, v in response.headers.items() if k.lower() != "content-encoding"
    }
    return httpx.Response(
        response.status_code,
        headers=headers,
        content=b"".join(chunks),
        request=response.request,
    )


def get_json(url: str, params: dict[str, str], headers: dict[str, str]) -> Any:
    attempt = 1
    while True:
        wait_turn(urlsplit(url).netloc)
        try:
            response = get(url, params, headers)
        except httpx.TransportError as error:
            if attempt == ATTEMPTS:
                raise RuntimeError(
                    f"{error!r} from {url} after {ATTEMPTS} tries"
                ) from error
            time.sleep(RETRY_SECONDS * attempt)
        else:
            if response.is_error:
                if not is_busy(response) or attempt == ATTEMPTS:
                    raise RuntimeError(
                        f"{response.status_code} from {response.url}: {response.text[:300]}"
                    )
            else:
                # A 200 can still carry a broken body: SF sent one on 2026-12-03.
                try:
                    return response.json()
                except ValueError as error:
                    if attempt == ATTEMPTS:
                        raise RuntimeError(
                            f"not JSON from {response.url} after {ATTEMPTS} tries: {response.text[:300]}"
                        ) from error
            time.sleep(retry_delay(response, attempt))
        attempt += 1
