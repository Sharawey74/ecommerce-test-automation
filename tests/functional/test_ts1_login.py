"""TS1 Login and account (brief B1). TC1.1 and TC1.3-1.5 follow in phase 3."""

from __future__ import annotations

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.pages.login_page import LoginPage
from vv.utils.account_api import TestUser
from vv.utils.timing_log import RecordTiming


@pytest.mark.functional
class TestTS1Login:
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
