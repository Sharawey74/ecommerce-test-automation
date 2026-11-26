"""Fixtures shared by every test. Site fixtures live in tests/functional/conftest.py."""

from __future__ import annotations

import os
from collections.abc import Iterator

# Avast's web shield sets SSLKEYLOGFILE to its own named pipe; Python's OpenSSL then hangs
# ("OPENSSL_Uplink: no OPENSSL_Applink") when Selenium opens its first connection.
# Must run before Selenium/urllib3 create an SSL context.
os.environ.pop("SSLKEYLOGFILE", None)

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.utils import live_report
from vv.utils.driver_factory import make_driver
from vv.utils.log import setup_logging


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--live",
        action="store_true",
        help="one PASS/FAIL/SKIP line per test instead of dots (use with -q)",
    )


def pytest_configure(config: pytest.Config) -> None:
    setup_logging()
    if config.getoption("live"):
        live_report.register(config)


@pytest.fixture
def driver() -> Iterator[WebDriver]:
    """A fresh Chrome per test (setup), closed after it (teardown). HEADLESS=1 hides it."""
    d = make_driver(headless=os.getenv("HEADLESS") == "1")
    yield d
    d.quit()
