"""Framework self-test: Chrome, ChromeDriver and the page timer work without the site under test."""

from __future__ import annotations

from pathlib import Path

from selenium.webdriver.remote.webdriver import WebDriver

from vv.utils.page_timer import read_timing


def test_read_timing_orders_milestones(driver: WebDriver, tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("<!doctype html><title>t</title><p>hello</p>", encoding="utf-8")
    driver.get(page.as_uri())

    t = read_timing(driver)

    assert 0 <= t.ttfb_ms <= t.dom_ready_ms <= t.load_ms
    assert t.load_ms > 0
