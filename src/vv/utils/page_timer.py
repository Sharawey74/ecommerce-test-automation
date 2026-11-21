"""Read a page's load timing from the browser's Navigation Timing entry.

Single-user measurement taken inside normal test runs: it adds no traffic to the site.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

_JS = (
    "const n = performance.getEntriesByType('navigation')[0];"
    "return n ? [n.responseStart, n.domContentLoadedEventEnd, n.loadEventEnd] : null;"
)


@dataclass(frozen=True, slots=True)
class Timing:
    """Milliseconds from navigation start."""

    ttfb_ms: float
    dom_ready_ms: float
    load_ms: float


def read_timing(driver: WebDriver, timeout_s: float = 30) -> Timing:
    """Return the current page's timing, waiting until the load event has finished.

    ``loadEventEnd`` is 0 until the load handler returns, so reading it straight after
    ``driver.get()`` can give 0. This waits for a non-zero value.
    """

    def _loaded(d: WebDriver) -> list[Any] | Literal[False]:
        values = d.execute_script(_JS)
        return values if values and values[2] > 0 else False

    values: list[Any] = WebDriverWait(driver, timeout_s).until(
        _loaded, "No completed navigation timing entry for this page"
    )
    ttfb, dom_ready, load = (float(v) for v in values)
    return Timing(ttfb_ms=ttfb, dom_ready_ms=dom_ready, load_ms=load)
