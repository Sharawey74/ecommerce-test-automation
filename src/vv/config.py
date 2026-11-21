"""Every constant the suite uses: site, paths, timeouts, timing thresholds, test card."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

BASE_URL = "https://automationexercise.com"

ROOT_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = ROOT_DIR / "reports"
TIMING_CSV = REPORTS_DIR / "timing.csv"
RUN_LOG = REPORTS_DIR / "run.log"
SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"
DOWNLOADS_DIR = REPORTS_DIR / "downloads"

EXPLICIT_WAIT_S = 10.0
"""Default timeout of every explicit wait. Implicit waits stay at 0."""
PAGE_LOAD_TIMEOUT_S = 30.0
API_TIMEOUT_S = 15.0

AD_URL_PATTERNS = (
    "*googlesyndication.com*",
    "*doubleclick.net*",
    "*googleadservices.com*",
    "*adservice.google.com*",
    "*fundingchoicesmessages.google.com*",
)
"""Ad hosts blocked in the test browser: full-page ads cover the elements tests click."""


@dataclass(frozen=True, slots=True)
class Threshold:
    """Page-load limits in milliseconds: at or under ``good`` is good, over ``poor`` fails."""

    good_ms: float
    poor_ms: float


TTFB = Threshold(good_ms=800, poor_ms=1800)
DOM_READY = Threshold(good_ms=2000, poor_ms=4000)
LOAD = Threshold(good_ms=3000, poor_ms=6000)


@dataclass(frozen=True, slots=True)
class TestCard:
    """An invented card for the site's fake payment form. Not a real card."""

    __test__ = False  # not a pytest test class

    name: str
    number: str
    cvc: str
    expiry_month: str
    expiry_year: str


TEST_CARD = TestCard(
    name="VV Test",
    number="4111111111111111",
    cvc="123",
    expiry_month="12",
    expiry_year="2030",
)
