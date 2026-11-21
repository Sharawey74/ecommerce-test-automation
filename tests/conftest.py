"""Fixtures shared by every test. Amazon-specific fixtures live in tests/amazon/conftest.py."""

from __future__ import annotations

import os
from collections.abc import Iterator

# Avast's web shield sets SSLKEYLOGFILE to its own named pipe; Python's OpenSSL then hangs
# ("OPENSSL_Uplink: no OPENSSL_Applink") when Selenium opens its first connection.
# Must run before Selenium/urllib3 create an SSL context.
os.environ.pop("SSLKEYLOGFILE", None)

import pytest
from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver


@pytest.fixture
def driver() -> Iterator[WebDriver]:
    """A fresh Chrome per test. Selenium Manager downloads the matching ChromeDriver."""
    opts = webdriver.ChromeOptions()
    if os.getenv("HEADLESS") == "1":
        opts.add_argument("--headless=new")
    d = webdriver.Chrome(options=opts)
    yield d
    d.quit()
