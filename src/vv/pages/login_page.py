"""/login: the login form and the new-user signup form side by side."""

from __future__ import annotations

from typing import ClassVar

from selenium.webdriver.common.by import By

from vv.pages.base_page import BasePage, Locator


class LoginPage(BasePage):
    PATH: ClassVar[str] = "/login"

    LOGIN_EMAIL: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='login-email']")
    LOGIN_PASSWORD: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='login-password']")
    LOGIN_BUTTON: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='login-button']")
    LOGIN_ERROR: ClassVar[Locator] = (By.CSS_SELECTOR, "form[action='/login'] p")

    SIGNUP_NAME: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='signup-name']")
    SIGNUP_EMAIL: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='signup-email']")
    SIGNUP_BUTTON: ClassVar[Locator] = (By.CSS_SELECTOR, "[data-qa='signup-button']")
    SIGNUP_ERROR: ClassVar[Locator] = (By.CSS_SELECTOR, "form[action='/signup'] p")

    def login(self, email: str, password: str) -> None:
        """Submit the login form and wait for the next page to load."""
        self.type_into(self.LOGIN_EMAIL, email)
        self.type_into(self.LOGIN_PASSWORD, password)
        self.click_and_wait_for_navigation(self.LOGIN_BUTTON)

    def login_error(self) -> str:
        """Text of the login error, e.g. 'Your email or password is incorrect!'."""
        return self.find(self.LOGIN_ERROR).text.strip()

    def start_signup(self, name: str, email: str) -> None:
        """Submit the signup form; leads to /signup (account form or 'already exist')."""
        self.type_into(self.SIGNUP_NAME, name)
        self.type_into(self.SIGNUP_EMAIL, email)
        self.click_and_wait_for_navigation(self.SIGNUP_BUTTON)

    def signup_error(self) -> str:
        """Text of the signup error, e.g. 'Email Address already exist!'."""
        return self.find(self.SIGNUP_ERROR).text.strip()
