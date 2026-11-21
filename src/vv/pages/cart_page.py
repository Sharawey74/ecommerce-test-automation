"""/view_cart: cart rows, delete, empty-cart message, proceed to checkout."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement

from vv.pages.base_page import BasePage, Locator, parse_price


@dataclass(frozen=True, slots=True)
class CartRow:
    product_id: int
    name: str
    price: int
    quantity: int
    total: int


ROWS: Locator = (By.CSS_SELECTOR, "tbody tr[id^='product-']")


def read_rows(rows: list[WebElement]) -> list[CartRow]:
    """Parse cart / order-review table rows (same markup on /view_cart and /checkout)."""
    return [
        CartRow(
            product_id=int((row.get_attribute("id") or "").removeprefix("product-")),
            name=row.find_element(By.CSS_SELECTOR, ".cart_description h4").text.strip(),
            price=parse_price(row.find_element(By.CSS_SELECTOR, ".cart_price").text),
            quantity=int(row.find_element(By.CSS_SELECTOR, ".cart_quantity").text.strip()),
            total=parse_price(row.find_element(By.CSS_SELECTOR, ".cart_total_price").text),
        )
        for row in rows
    ]


class CartPage(BasePage):
    PATH: ClassVar[str] = "/view_cart"

    TABLE: ClassVar[Locator] = (By.ID, "cart_info_table")
    EMPTY: ClassVar[Locator] = (By.ID, "empty_cart")
    PROCEED: ClassVar[Locator] = (By.CSS_SELECTOR, "a.check_out")
    GUEST_MODAL: ClassVar[Locator] = (By.ID, "checkoutModal")
    GUEST_MODAL_TEXT: ClassVar[Locator] = (By.CSS_SELECTOR, "#checkoutModal .modal-content")

    def rows(self) -> list[CartRow]:
        """Rows in the cart, [] when it is empty."""
        if self.is_empty():
            return []
        self.find(self.TABLE)
        return read_rows(self.driver.find_elements(*ROWS))

    def is_empty(self) -> bool:
        """True when 'Cart is empty!' is visible. Does not wait."""
        found = self.driver.find_elements(*self.EMPTY)
        return bool(found) and found[0].is_displayed()

    def delete(self, product_id: int) -> None:
        """Click the row's delete button (AJAX) and wait until the row is gone."""
        row: Locator = (By.ID, f"product-{product_id}")
        self.clickable(
            (By.CSS_SELECTOR, f".cart_quantity_delete[data-product-id='{product_id}']")
        ).click()
        self.wait_invisible(row)

    def wait_empty(self) -> None:
        self.find(self.EMPTY)

    def proceed_to_checkout(self) -> None:
        """Logged in: loads /checkout. Guest: opens the register / login modal instead."""
        self.clickable(self.PROCEED).click()

    def checkout(self) -> None:
        """Logged in only: Proceed To Checkout and wait for /checkout to load."""
        self.click_and_wait_for_navigation(self.PROCEED)

    def guest_modal_text(self) -> str:
        return self.find(self.GUEST_MODAL_TEXT).text.strip()
