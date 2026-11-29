"""Bounded retries for transient free-tier AI provider outages."""

from __future__ import annotations

import time
import urllib.error
import urllib.request


TRANSIENT_HTTP_STATUSES = {408, 409, 425, 429, 500, 502, 503, 504}


def is_transient_provider_error(error: BaseException) -> bool:
    """Return whether retrying another provider is reasonable."""
    message = str(error).lower()
    return any(
        token in message
        for token in (
            "http 408", "http 409", "http 425", "http 429",
            "http 500", "http 502", "http 503", "http 504",
            "timed out", "timeout", "temporarily unavailable",
        )
    )


def open_url_with_retry(
    request: urllib.request.Request,
    timeout: int,
    provider: str,
    operation: str,
    attempts: int = 4,
):
    """Open a provider request with bounded exponential backoff.

    Retries only transient HTTP/network failures. Authentication, invalid model,
    malformed request, and other permanent errors fail immediately.
    """
    for attempt in range(attempts):
        try:
            return urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:800]
            if error.code not in TRANSIENT_HTTP_STATUSES or attempt == attempts - 1:
                raise RuntimeError(
                    f"{provider} {operation} API returned HTTP {error.code}: {detail}"
                ) from None
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == attempts - 1:
                reason = getattr(error, "reason", error)
                raise RuntimeError(
                    f"could not reach {provider} {operation} API after {attempts} attempts: {reason}"
                ) from None
        time.sleep(min(2 ** (attempt + 1), 8))
    raise RuntimeError(f"{provider} {operation} API failed after {attempts} attempts")
