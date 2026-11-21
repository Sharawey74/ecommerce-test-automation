"""TS1 Login and account (brief B1): register, valid and invalid login, duplicate email, logout."""

from __future__ import annotations

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.pages.login_page import LoginPage
from vv.pages.signup_page import SignupPage
from vv.utils.account_api import TestUser
from vv.utils.timing_log import RecordTiming


@pytest.mark.functional
class TestTS1Login:
    @pytest.mark.req("REQ-01")
    def test_tc1_1_register_new_user(
        self, driver: WebDriver, ui_user: TestUser, page_timing: RecordTiming
    ) -> None:
        """Sign up with a new email and fill the account form.

        Expected: "ACCOUNT CREATED!", and after Continue the header shows "Logged in as <name>".
        """
        LoginPage(driver).open().start_signup(ui_user.name, ui_user.email)
        signup = SignupPage(driver)
        signup.fill_account_form(ui_user)
        signup.create_account()
        page_timing("TC1.1")

        created = signup.account_created_text()
        signup.continue_to_home()
        name = signup.logged_in_name()

        assert created.upper() == "ACCOUNT CREATED!", f"page shows {created!r}"
        assert name == ui_user.name, f"header shows 'Logged in as {name}'"

    @pytest.mark.req("REQ-02")
    def test_tc1_2_valid_login(
        self, driver: WebDriver, user: TestUser, page_timing: RecordTiming
    ) -> None:
        """Log in with the fixture user's email and password.

        Expected: the header shows "Logged in as <name>".
        """
        page = LoginPage(driver).open()
        page.login(user.email, user.password)
        page_timing("TC1.2")

        name = page.logged_in_name()

        assert name == user.name, f"header shows 'Logged in as {name}', expected {user.name!r}"

    @pytest.mark.req("REQ-03")
    def test_tc1_3_wrong_password_rejected(
        self, driver: WebDriver, user: TestUser, page_timing: RecordTiming
    ) -> None:
        """Log in with the right email and a wrong password.

        Expected: "Your email or password is incorrect!", still on /login, not logged in.
        """
        page = LoginPage(driver).open()
        page.login(user.email, user.password + "-wrong")
        page_timing("TC1.3")

        error = page.login_error()

        assert error == "Your email or password is incorrect!", f"message is {error!r}"
        assert page.path == "/login", f"ended on {page.path}"
        assert page.logged_in_name() is None, "header says the user is logged in"

    @pytest.mark.req("REQ-04")
    def test_tc1_4_duplicate_email_rejected(
        self, driver: WebDriver, user: TestUser, page_timing: RecordTiming
    ) -> None:
        """Start a signup with an email that is already registered.

        Expected: "Email Address already exist!" and no account form.
        """
        page = LoginPage(driver).open()
        page.start_signup(user.name, user.email)
        page_timing("TC1.4")

        error = page.signup_error()

        assert error == "Email Address already exist!", f"message is {error!r}"
        assert not SignupPage(driver).has_account_form(), "the account form is shown"

    @pytest.mark.req("REQ-05")
    def test_tc1_5_logout_ends_session(
        self, driver: WebDriver, logged_in: TestUser, page_timing: RecordTiming
    ) -> None:
        """Log in, then click Logout.

        Expected: on /login, the header shows "Signup / Login" and no "Logged in as".
        """
        page = LoginPage(driver)
        page.logout()
        page_timing("TC1.5")

        assert page.path == "/login", f"ended on {page.path}"
        assert page.is_present(page.LOGIN_LINK), "no 'Signup / Login' link in the header"
        assert page.logged_in_name() is None, "header still says 'Logged in as'"
