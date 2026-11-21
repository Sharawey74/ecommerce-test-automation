"""/checkout: delivery and billing address, order review, total, place order."""

from __future__ import annotations

from typing import ClassVar

from selenium.webdriver.common.by import By

from vv.pages.base_page import BasePage, Locator, parse_price
from vv.pages.cart_page import ROWS, CartRow, read_rows


class CheckoutPage(BasePage):
    PATH: ClassVar[str] = "/checkout"

    DELIVERY_ADDRESS: ClassVar[Locator] = (By.ID, "address_delivery")
    BILLING_ADDRESS: ClassVar[Locator] = (By.ID, "address_invoice")
    REVIEW_TABLE: ClassVar[Locator] = (By.ID, "cart_info")
    TOTAL_AMOUNT: ClassVar[Locator] = (
        By.XPATH,
        "//div[@id='cart_info']//tr[.//h4[contains(., 'Total Amount')]]"
        "//p[@class='cart_total_price']",
    )
    PLACE_ORDER: ClassVar[Locator] = (By.CSS_SELECTOR, "a[href='/payment']")

    def delivery_address(self) -> str:
        """The delivery block as text, one line per field."""
        return self.find(self.DELIVERY_ADDRESS).text

    def billing_address(self) -> str:
        return self.find(self.BILLING_ADDRESS).text

    def rows(self) -> list[CartRow]:
        table = self.find(self.REVIEW_TABLE)
        return read_rows(table.find_elements(*ROWS))

    def total_amount(self) -> int:
        return parse_price(self.find(self.TOTAL_AMOUNT).text)

    def place_order(self) -> None:
        """Leads to /payment."""
        self.click_and_wait_for_navigation(self.PLACE_ORDER)
