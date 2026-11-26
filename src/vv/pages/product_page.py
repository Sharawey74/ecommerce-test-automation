"""/product_details/<id>: category, brand, price, quantity, add to cart and its modal."""

from __future__ import annotations

from typing import ClassVar

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from vv.pages.base_page import BasePage, Locator, parse_price
from vv.utils.driver_factory import wait
from vv.utils.guard import skip_if_server_error, skip_if_unanswered, watch_requests


class ProductPage(BasePage):
    INFO: ClassVar[Locator] = (By.CSS_SELECTOR, ".product-information")
    NAME: ClassVar[Locator] = (By.CSS_SELECTOR, ".product-information h2")
    PRICE: ClassVar[Locator] = (By.CSS_SELECTOR, ".product-information span > span")
    INFO_LINES: ClassVar[Locator] = (By.CSS_SELECTOR, ".product-information p")
    QUANTITY: ClassVar[Locator] = (By.ID, "quantity")
    ADD_TO_CART: ClassVar[Locator] = (By.CSS_SELECTOR, ".product-information button.cart")

    MODAL: ClassVar[Locator] = (By.ID, "cartModal")
    MODAL_TEXT: ClassVar[Locator] = (By.CSS_SELECTOR, "#cartModal .modal-content")
    MODAL_VIEW_CART: ClassVar[Locator] = (By.CSS_SELECTOR, "#cartModal a[href='/view_cart']")
    MODAL_CONTINUE: ClassVar[Locator] = (By.CSS_SELECTOR, "#cartModal .close-modal")

    def open_product(self, product_id: int) -> ProductPage:
        return self.open(f"/product_details/{product_id}")

    def name(self) -> str:
        return self.find(self.NAME).text.strip()

    def price(self) -> int:
        return parse_price(self.find(self.PRICE).text)

    def _info_value(self, label: str) -> str:
        self.find(self.INFO)
        for line in self.driver.find_elements(*self.INFO_LINES):
            text = line.text.strip()
            if text.startswith(label):
                return text.removeprefix(label).strip()
        raise ValueError(f"no '{label}' line on {self.path}")

    def category(self) -> str:
        """E.g. 'Women > Dress'."""
        return self._info_value("Category:")

    def brand(self) -> str:
        return self._info_value("Brand:")

    def set_quantity(self, value: str) -> None:
        """Type any value, valid or not (the field's min=1 is not enforced by the site)."""
        self.type_into(self.QUANTITY, value)

    def add_to_cart(self) -> str:
        """Click "Add to cart" (AJAX) and return the modal's text once it shows.

        The site's cart.js shows the modal only when ``/add_to_cart/<id>`` succeeds. If no modal
        shows and that call got no answer or a 5xx, the test is skipped; if the site did answer,
        the timeout stands as a failure.
        """
        button = self.clickable(self.ADD_TO_CART)
        watch_requests(self.driver)
        button.click()
        try:
            return self.find(self.MODAL_TEXT).text.strip()
        except TimeoutException:
            skip_if_unanswered(self.driver, "/add_to_cart/")
            raise

    def try_add_to_cart(self, timeout_s: float = 5.0) -> str | None:
        """Click "Add to cart"; the modal's text, or None when no modal shows in time.

        For invalid input, where no modal is the wanted result. A missing modal counts as a
        rejection only when the site did not answer ``/add_to_cart/`` with a 5xx; a 5xx is a
        skip, so an unavailable site can never pass a negative test.
        """
        button = self.clickable(self.ADD_TO_CART)
        watch_requests(self.driver)
        button.click()
        try:
            return (
                wait(self.driver, timeout_s)
                .until(EC.visibility_of_element_located(self.MODAL_TEXT))
                .text.strip()
            )
        except TimeoutException:
            skip_if_server_error(self.driver, "/add_to_cart/")
            return None

    def continue_shopping(self) -> None:
        """Close the modal and wait until it is gone."""
        self.clickable(self.MODAL_CONTINUE).click()
        self.wait_invisible(self.MODAL)

    def view_cart(self) -> None:
        self.clickable(self.MODAL_VIEW_CART)
        self.click_and_wait_for_navigation(self.MODAL_VIEW_CART)
