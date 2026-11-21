"""Fixtures for the functional suite on automationexercise.com.

Run one test at a time (never in parallel): bursts of requests get HTTP 503.
"""

from __future__ import annotations

import re
from collections.abc import Generator, Iterator
from pathlib import Path
from typing import Any

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv import config
from vv.pages.flows import PlacedOrder, place_order
from vv.pages.login_page import LoginPage
from vv.utils.account_api import (
    SiteUnavailableError,
    TestUser,
    create_account,
    delete_account,
    new_test_user,
)
from vv.utils.driver_factory import set_download_dir
from vv.utils.log import get_logger
from vv.utils.page_timer import read_timing
from vv.utils.timing_log import RecordTiming, append_timing, new_run_id

log = get_logger("vv.functional")


@pytest.fixture(scope="session")
def run_id() -> str:
    """One id for every timing row of this pytest session."""
    return new_run_id()


@pytest.fixture
def user() -> Iterator[TestUser]:
    """A fresh account created through the API before the test and deleted after it."""
    u = new_test_user()
    try:
        create_account(u)
    except SiteUnavailableError as exc:
        pytest.skip(f"site unavailable: {exc}")
    yield u
    try:
        delete_account(u)
    except Exception:  # teardown must not hide the test result
        log.exception("could not delete test account %s", u.email)


@pytest.fixture
def ui_user() -> Iterator[TestUser]:
    """New user data for a test that registers through the UI; deleted via the API after."""
    u = new_test_user()
    yield u
    try:
        delete_account(u)
    except Exception:  # the test may have failed before the account existed
        log.info("no account to delete for %s", u.email)


@pytest.fixture
def logged_in(driver: WebDriver, user: TestUser) -> TestUser:
    """``user`` logged in through the login form; the browser ends on the home page."""
    page = LoginPage(driver).open()
    page.login(user.email, user.password)
    page.wait_logged_in_name()
    return user


@pytest.fixture
def placed_order(driver: WebDriver, logged_in: TestUser) -> PlacedOrder:
    """Logged-in user who ordered product 1 (Blue Top) with the test card; on /payment_done."""
    return place_order(driver, 1)


@pytest.fixture
def download_dir(driver: WebDriver, tmp_path: Path) -> Path:
    """An empty folder that receives this test's browser downloads."""
    path = tmp_path / "downloads"
    set_download_dir(driver, path)
    return path


@pytest.fixture
def page_timing(driver: WebDriver, run_id: str, request: pytest.FixtureRequest) -> RecordTiming:
    """Call ``page_timing("TC1.2")`` right after the timed navigation to record its timing.

    Recorded only, never asserted: the verdict comes later from the timing report.
    """

    def record(tc: str) -> None:
        timing = read_timing(driver)
        append_timing(run_id, tc, driver.current_url, timing)
        log.info("%s timing %s %s", request.node.name, driver.current_url, timing)

    return record


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, Any, None]:
    """On a failed test, save a screenshot to reports/screenshots and add it to the HTML report."""
    outcome = yield
    report: pytest.TestReport = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    driver = getattr(item, "funcargs", {}).get("driver")
    if driver is None:
        return
    config.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    path = config.SCREENSHOTS_DIR / f"{re.sub(r'[^A-Za-z0-9_.-]+', '_', item.name)}.png"
    try:
        png_b64 = driver.get_screenshot_as_base64()
        driver.save_screenshot(str(path))
    except Exception:
        log.exception("screenshot failed for %s", item.nodeid)
        return
    log.info("%s failed; screenshot %s", item.nodeid, path)
    html = item.config.pluginmanager.getplugin("html")
    if html is not None:
        extras = getattr(report, "extras", [])
        extras.append(html.extras.png(png_b64))
        setattr(report, "extras", extras)  # pytest-html 4 reads report.extras  # noqa: B010
