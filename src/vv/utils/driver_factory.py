"""Create the test browser and its explicit waits.

Selenium Manager (built into Selenium 4) downloads the ChromeDriver that matches the installed
Chrome; it plays the role of the brief's WebDriverManager.
"""

from __future__ import annotations

from pathlib import Path

from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from vv import config


def chrome_options(headless: bool = False) -> webdriver.ChromeOptions:
    """Chrome settings for the suite: fixed window, no password pop-ups, downloads to reports/."""
    opts = webdriver.ChromeOptions()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1366,900")
    opts.add_experimental_option(
        "prefs",
        {
            # Chrome's "change your password" warning covers the page after a login.
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.password_manager_leak_detection": False,
            "download.default_directory": str(config.DOWNLOADS_DIR),
            "download.prompt_for_download": False,
        },
    )
    return opts


def make_driver(headless: bool = False) -> WebDriver:
    """Start Chrome with explicit waits only (implicit wait 0) and ad hosts blocked."""
    driver = webdriver.Chrome(options=chrome_options(headless))
    driver.implicitly_wait(0)
    driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT_S)
    driver.execute_cdp_cmd("Network.enable", {})
    driver.execute_cdp_cmd("Network.setBlockedURLs", {"urls": list(config.AD_URL_PATTERNS)})
    return driver


def set_download_dir(driver: WebDriver, path: Path) -> None:
    """Send this browser's downloads to ``path`` (one folder per test keeps them apart)."""
    path.mkdir(parents=True, exist_ok=True)
    driver.execute_cdp_cmd(
        "Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": str(path)}
    )


def wait_for_download(driver: WebDriver, folder: Path, timeout_s: float = 20.0) -> Path:
    """Wait until ``folder`` holds a finished download (no .crdownload) and return it."""

    def _finished(_: WebDriver) -> Path | bool:
        files = [f for f in folder.glob("*") if f.suffix != ".crdownload"]
        return files[0] if files else False

    found = WebDriverWait(driver, timeout_s).until(_finished, f"no download in {folder}")
    if not isinstance(found, Path):
        raise TypeError(f"expected a path, got {found!r}")
    return found


def wait(driver: WebDriver, timeout_s: float = config.EXPLICIT_WAIT_S) -> WebDriverWait[WebDriver]:
    """An explicit wait with the suite's default timeout."""
    return WebDriverWait(driver, timeout_s)
