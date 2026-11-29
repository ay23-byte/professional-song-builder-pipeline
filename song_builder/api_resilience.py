# ruff: noqa: I001
"""Bounded retries for transient free-tier AI provider outages."""

import os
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



def call_with_auto_fallback(primary: str, auto_requested: bool, operation):
    """Try the preferred provider, its configured peer, then retry the preferred one.

    The final retry matters when the secondary provider is blocked at the network edge
    (for example Groq HTTP 403/Cloudflare 1010) while the primary had a transient outage.
    Explicit provider selections never switch providers.
    """
    if not auto_requested:
        return primary, operation(primary)

    alternate = "groq" if primary == "gemini" else "gemini"
    candidates = [primary]
    if os.getenv("GROQ_API_KEY" if alternate == "groq" else "GEMINI_API_KEY"):
        candidates.extend([alternate, primary])

    failures = []
    for candidate in candidates:
        try:
            return candidate, operation(candidate)
        except RuntimeError as error:
            failures.append(f"{candidate}: {error}")

    raise RuntimeError(
        "All configured AI providers failed in auto mode. " + " | ".join(failures)
    )
