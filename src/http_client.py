"""Tiny stdlib-only HTTP helper shared by the API tasks.

Uses urllib so the project has no runtime dependency beyond matplotlib.
Retries transient failures (timeouts, 5xx, 429) with exponential backoff.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

USER_AGENT = "accuknox-assignment/1.0 (+https://github.com/HarshVadher12)"


class ApiError(RuntimeError):
    """Raised when the API cannot be reached or returns unusable data."""


def get_json(url: str, *, timeout: float = 10.0, retries: int = 3, backoff: float = 0.5) -> Any:
    """GET `url` and return the decoded JSON body.

    Retries on network errors, HTTP 429 and HTTP 5xx. Client errors (4xx) fail fast.
    """
    if not url.lower().startswith(("http://", "https://")):
        raise ApiError(f"Only http(s) URLs are allowed, got: {url!r}")

    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = response.read()
            return json.loads(payload.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and exc.code < 500:
                raise ApiError(f"HTTP {exc.code} from {url}") from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
        except json.JSONDecodeError as exc:
            raise ApiError(f"Response from {url} is not valid JSON") from exc

        if attempt < retries:
            time.sleep(backoff * 2 ** (attempt - 1))

    raise ApiError(f"Failed to fetch {url} after {retries} attempts: {last_error}")
