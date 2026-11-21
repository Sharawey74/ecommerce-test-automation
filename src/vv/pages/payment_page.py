"""/payment and /payment_done/<n>: card form, order placed, invoice, continue."""

from __future__ import annotations

from typing import ClassVar

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from vv import config
from vv.config import TestCard
from vv.pages.base_page import BasePage, Locator
from vv.utils.driver_factory import wait


class PaymentPage(BasePage):
    PATH: ClassVar[str] = "/payment"

    NAME_ON_CARD: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='name-on-card']")
    CARD_NUMBER: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='card-number']")
    CVC: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='cvc']")
    EXPIRY_MONTH: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='expiry-month']")
    EXPIRY_YEAR: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='expiry-year']")
    PAY: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='pay-button']")

    ORDER_PLACED: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='order-placed']")
    CONFIRMATION: ClassVar[Locator] = (
        By.XPATH,
        "//p[contains(., 'Congratulations! Your order has been confirmed!')]",
    )
    DOWNLOAD_INVOICE: ClassVar[Locator] = (By.CSS_SELECTOR, "a[href^='/download_invoice']")
    CONTINUE: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='continue-button']")

    def fill_card(self, card: TestCard) -> None:
        self.type_into(self.NAME_ON_CARD, card.name)
        self.type_into(self.CARD_NUMBER, card.number)
        self.type_into(self.CVC, card.cvc)
        self.type_into(self.EXPIRY_MONTH, card.expiry_month)
        self.type_into(self.EXPIRY_YEAR, card.expiry_year)

    def pay(self) -> None:
        """Submit the card form; with valid data leads to /payment_done/<n>."""
        self.click_and_wait_for_navigation(self.PAY)

    def try_pay(self, timeout_s: float = 5.0) -> bool:
        """Click Pay where the form may refuse to submit; True when a new page loaded."""
        button = self.clickable(self.PAY)
        button.click()
        try:
            wait(self.driver, timeout_s).until(EC.staleness_of(button))
        except TimeoutException:
            return False
        wait(self.driver, config.PAGE_LOAD_TIMEOUT_S).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        self.guard()
        return True

    def order_placed_text(self) -> str | None:
        """'ORDER PLACED!' heading text, or None when absent. Does not wait."""
        found = self.driver.find_elements(*self.ORDER_PLACED)
        return found[0].text.strip() if found else None

    def wait_order_placed(self) -> str:
        return self.find(self.ORDER_PLACED).text.strip()

    def has_confirmation_message(self) -> bool:
        return self.is_present(self.CONFIRMATION)

    def download_invoice(self) -> None:
        self.clickable(self.DOWNLOAD_INVOICE).click()

    def continue_shopping(self) -> None:
        """Leads to the home page."""
        self.click_and_wait_for_navigation(self.CONTINUE)
