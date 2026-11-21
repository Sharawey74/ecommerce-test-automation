"""Turn an unavailable site into a skipped test, never a failure.

Automation Exercise answers bursts of requests with HTTP 503. That is an environment problem,
not a defect, so every page object calls ``guard`` after a navigation.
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
