"""Turn an unavailable site into a skipped test, never a failure.

Automation Exercise answers bursts of requests with HTTP 503. That is an environment problem,
not a defect, so every page object calls ``guard`` after a navigation. The same holds for a
page that never finishes loading and for an AJAX call the site never answers (or answers 5xx).
"""

from __future__ import annotations

import re

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

# responseStatus is Navigation Timing Level 2 (Chrome 109+); 0 for file:// pages or when unknown.
_JS = (
    "const n = performance.getEntriesByType('navigation')[0];"
    "const body = document.body ? document.body.innerText.trim().slice(0, 200) : '';"
    "return [n && n.responseStatus ? n.responseStatus : 0, document.title || '', body];"
)
_ERROR_TITLE = re.compile(r"^\s*5\d\d\b")


def unavailable_reason(status: int, title: str, body_text: str) -> str | None:
    """Why the page counts as unavailable, or None when it looks like a real page."""
    if status >= 500:
        return f"HTTP {status}"
    if _ERROR_TITLE.match(title):
        return f"error page '{title.strip()}'"
    if not title.strip() and not body_text.strip():
        return "blank page"
    return None


def guard(driver: WebDriver) -> None:
    """Skip the running test when the current page is a 5xx or blank page."""
    status, title, body_text = driver.execute_script(_JS)
    reason = unavailable_reason(int(status), str(title), str(body_text))
    if reason is not None:
        pytest.skip(f"site unavailable: {reason} at {driver.current_url}")


# Resource Timing for AJAX calls. The buffer is enlarged and cleared before the click, so the
# ads on the page cannot fill it and hide the request we are looking for.
_WATCH_JS = "performance.setResourceTimingBufferSize(5000); performance.clearResourceTimings();"
_STATUSES_JS = (
    "return performance.getEntriesByType('resource')"
    ".filter(e => e.name.includes(arguments[0])).map(e => e.responseStatus || 0);"
)


def watch_requests(driver: WebDriver) -> None:
    """Start a clean record of the page's requests; call right before a click that sends one."""
    driver.execute_script(_WATCH_JS)


def no_answer_reason(request: str, statuses: list[int]) -> str | None:
    """Why ``request`` counts as unanswered, or None when the site did answer it.

    ``statuses`` are the HTTP codes of the matching requests since ``watch_requests``; a request
    still pending has no entry yet. 0 means the browser could not tell, which is not a skip.
    """
    if not statuses:
        return f"no answer to {request}"
    if statuses[-1] >= 500:
        return f"HTTP {statuses[-1]} on {request}"
    return None


def _statuses(driver: WebDriver, request: str) -> list[int]:
    return [int(s) for s in driver.execute_script(_STATUSES_JS, request)]


def skip_if_unanswered(driver: WebDriver, request: str) -> None:
    """After an expected AJAX result did not show: skip when the site never answered the call."""
    reason = no_answer_reason(request, _statuses(driver, request))
    if reason is not None:
        pytest.skip(f"site unavailable: {reason}")


def skip_if_server_error(driver: WebDriver, request: str) -> None:
    """After an AJAX result that may rightly be absent did not show: skip only on a 5xx answer.

    Unlike ``skip_if_unanswered``, a call that was never sent is not a skip: the page may have
    refused the input before sending anything, which is the behaviour a negative test wants.
    """
    statuses = _statuses(driver, request)
    if statuses and statuses[-1] >= 500:
        pytest.skip(f"site unavailable: HTTP {statuses[-1]} on {request}")


def skip_page_load_timeout(url: str, exc: Exception) -> None:
    """``driver.get`` gave up on a page that never finished loading: skip, it is not a defect."""
    first = str(getattr(exc, "msg", "") or exc).strip().splitlines()
    detail = first[0] if first else type(exc).__name__
    pytest.skip(f"site unavailable: page did not finish loading at {url} ({detail})")
