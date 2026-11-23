"""Base page: navigation, explicit waits and the site header shared by every page."""

from __future__ import annotations

import re
from typing import ClassVar, TypeVar

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC

from vv import config
from vv.utils.driver_factory import wait
from vv.utils.guard import guard, skip_page_load_timeout

Locator = tuple[str, str]

_PRICE = re.compile(r"-?\d+")
P = TypeVar("P", bound="BasePage")


def parse_price(text: str) -> int:
    """``'Rs. 1500'`` -> 1500; keeps a minus sign, because the cart can show negative totals."""
    match = _PRICE.search(text.replace(",", ""))
    if match is None:
        raise ValueError(f"no price in {text!r}")
    return int(match.group())


def _waited(locator: Locator, state: str) -> str:
    """Timeout message, e.g. "'#cartModal .modal-content' not visible after 10 s"."""
    return f"{locator[1]!r} not {state} after {config.EXPLICIT_WAIT_S:.0f} s"


class BasePage:
    """Common behaviour. Subclasses set ``PATH`` (relative to ``config.BASE_URL``)."""

    PATH: ClassVar[str] = "/"

    LOGGED_IN_AS: ClassVar[Locator] = (
        By.XPATH,
        "//ul[contains(@class, 'navbar-nav')]//a[contains(normalize-space(), 'Logged in as')]",
    )
    LOGOUT_LINK: ClassVar[Locator] = (By.CSS_SELECTOR, ".shop-menu a[href='/logout']")
    LOGIN_LINK: ClassVar[Locator] = (By.CSS_SELECTOR, ".shop-menu a[href='/login']")
    CART_LINK: ClassVar[Locator] = (By.CSS_SELECTOR, ".shop-menu a[href='/view_cart']")

    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    # navigation ------------------------------------------------------------

    def open(self: P, path: str | None = None) -> P:
        """Load ``path`` (default ``PATH``) and skip the test if the site is unavailable."""
        url = f"{config.BASE_URL}{path if path is not None else self.PATH}"
        try:
            self.driver.get(url)
        except TimeoutException as exc:  # page-load timeout or Chrome's renderer timeout
            skip_page_load_timeout(url, exc)
        self.guard()
        return self

    def guard(self) -> None:
        guard(self.driver)

    @property
    def path(self) -> str:
        """The current URL without the base URL, e.g. ``/login``."""
        return self.driver.current_url.removeprefix(config.BASE_URL) or "/"

    def click_and_wait_for_navigation(self, locator: Locator) -> None:
        """Click an element that loads a new page; wait for the old page to go, then guard."""
        element = self.clickable(locator)
        element.click()
        try:
            wait(self.driver).until(EC.staleness_of(element))
            wait(self.driver, config.PAGE_LOAD_TIMEOUT_S).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
        except TimeoutException:
            self.guard()
            raise
        self.guard()

    # waits -----------------------------------------------------------------

    def find(self, locator: Locator) -> WebElement:
        """Wait until the element is visible; a timeout on an error page becomes a skip."""
        try:
            return wait(self.driver).until(
                EC.visibility_of_element_located(locator), _waited(locator, "visible")
            )
        except TimeoutException:
            self.guard()
            raise

    def find_all(self, locator: Locator) -> list[WebElement]:
        """All matching elements once at least one is present; [] when none appear in time."""
        try:
            return wait(self.driver).until(EC.presence_of_all_elements_located(locator))
        except TimeoutException:
            self.guard()
            return []

    def clickable(self, locator: Locator) -> WebElement:
        try:
            return wait(self.driver).until(
                EC.element_to_be_clickable(locator), _waited(locator, "clickable")
            )
        except TimeoutException:
            self.guard()
            raise

    def wait_invisible(self, locator: Locator) -> None:
        wait(self.driver).until(
            EC.invisibility_of_element_located(locator), _waited(locator, "hidden")
        )

    def is_present(self, locator: Locator) -> bool:
        """True when the element exists now; never waits."""
        return bool(self.driver.find_elements(*locator))

    def type_into(self, locator: Locator, text: str) -> None:
        field = self.find(locator)
        field.clear()
        field.send_keys(text)

    # header ----------------------------------------------------------------

    def logged_in_name(self) -> str | None:
        """The name after "Logged in as", or None for a guest. Does not wait."""
        links = self.driver.find_elements(*self.LOGGED_IN_AS)
        if not links:
            return None
        return links[0].text.strip().removeprefix("Logged in as").strip()

    def wait_logged_in_name(self) -> str:
        """Wait for the "Logged in as" header and return the name."""
        self.find(self.LOGGED_IN_AS)
        name = self.logged_in_name()
        if name is None:
            raise RuntimeError("'Logged in as' header vanished")
        return name

    def logout(self) -> None:
        self.click_and_wait_for_navigation(self.LOGOUT_LINK)

    def go_to_cart(self) -> None:
        self.click_and_wait_for_navigation(self.CART_LINK)
