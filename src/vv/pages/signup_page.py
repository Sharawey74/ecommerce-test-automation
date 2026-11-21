"""/signup: the account form after the first signup step, then "Account Created!"."""

from __future__ import annotations

from typing import ClassVar

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from vv.pages.base_page import BasePage, Locator
from vv.utils.account_api import TestUser


class SignupPage(BasePage):
    PATH: ClassVar[str] = "/signup"

    TITLE_MR: ClassVar[Locator] = (By.ID, "id_gender1")
    PASSWORD: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='password']")
    DAYS: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='days']")
    MONTHS: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='months']")
    YEARS: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='years']")
    FIRST_NAME: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='first_name']")
    LAST_NAME: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='last_name']")
    COMPANY: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='company']")
    ADDRESS1: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='address']")
    ADDRESS2: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='address2']")
    COUNTRY: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='country']")
    STATE: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='state']")
    CITY: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='city']")
    ZIPCODE: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='zipcode']")
    MOBILE: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='mobile_number']")
    CREATE_ACCOUNT: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='create-account']")

    ACCOUNT_CREATED: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='account-created']")
    CONTINUE: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='continue-button']")

    def has_account_form(self) -> bool:
        return self.is_present(self.PASSWORD)

    def fill_account_form(self, user: TestUser) -> None:
        """Fill every field of the account form from ``user`` (name and email are prefilled)."""
        self.clickable(self.TITLE_MR).click()
        self.type_into(self.PASSWORD, user.password)
        Select(self.find(self.DAYS)).select_by_value("1")
        Select(self.find(self.MONTHS)).select_by_value("1")
        Select(self.find(self.YEARS)).select_by_value("2000")
        self.type_into(self.FIRST_NAME, user.first_name)
        self.type_into(self.LAST_NAME, user.last_name)
        self.type_into(self.COMPANY, user.company)
        self.type_into(self.ADDRESS1, user.address1)
        self.type_into(self.ADDRESS2, user.address2)
        Select(self.find(self.COUNTRY)).select_by_visible_text(user.country)
        self.type_into(self.STATE, user.state)
        self.type_into(self.CITY, user.city)
        self.type_into(self.ZIPCODE, user.zipcode)
        self.type_into(self.MOBILE, user.mobile_number)

    def create_account(self) -> None:
        """Submit the form; leads to /account_created."""
        self.click_and_wait_for_navigation(self.CREATE_ACCOUNT)

    def account_created_text(self) -> str:
        return self.find(self.ACCOUNT_CREATED).text.strip()

    def continue_to_home(self) -> None:
        self.click_and_wait_for_navigation(self.CONTINUE)
