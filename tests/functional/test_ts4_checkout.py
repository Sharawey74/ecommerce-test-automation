"""TS4 Checkout (brief B4): guest blocked, address, totals, required card fields."""

from __future__ import annotations

import re

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.pages.checkout_page import CheckoutPage
from vv.pages.flows import fill_cart, go_to_checkout
from vv.pages.payment_page import PaymentPage
from vv.utils.account_api import TestUser
from vv.utils.timing_log import RecordTiming


@pytest.mark.functional
class TestTS4Checkout:
    @pytest.mark.req("REQ-13")
    def test_tc4_1_guest_checkout_asks_to_log_in(self, driver: WebDriver) -> None:
        """As a guest: add product 1, open the cart, click Proceed To Checkout.

        Expected: a modal asks to register or log in; no address or payment form.
        """
        cart = fill_cart(driver, 1)
        cart.proceed_to_checkout()
        text = cart.guest_modal_text()

        assert re.search(r"register\s*/\s*login", text, re.I), f"modal says {text!r}"
        assert not cart.is_present(CheckoutPage.DELIVERY_ADDRESS), "address form shown"

    @pytest.mark.req("REQ-13")
    def test_tc4_2_guest_cannot_open_checkout(
        self, driver: WebDriver, page_timing: RecordTiming
    ) -> None:
        """As a guest with an item in the cart, open /checkout directly.

        Expected: redirect to /login, or at least no address, review or Place Order.
        """
        fill_cart(driver, 1)
        page = CheckoutPage(driver).open()
        page_timing("TC4.2")

        assert page.path.startswith("/login") or not page.is_present(page.PLACE_ORDER), (
            f"guest sees the checkout page at {page.path} with 'Place Order'"
        )

    @pytest.mark.req("REQ-14")
    def test_tc4_3_delivery_address_is_users(
        self, driver: WebDriver, logged_in: TestUser, page_timing: RecordTiming
    ) -> None:
        """Logged in, product 1 in the cart, Proceed To Checkout.

        Expected: the delivery address shows the user's name, address, city and country.
        """
        page = go_to_checkout(driver, 1)
        page_timing("TC4.3")

        address = page.delivery_address()
        u = logged_in
        missing = [
            v
            for v in (f"{u.first_name} {u.last_name}", u.address1, u.city, u.country)
            if v not in address
        ]

        assert not missing, f"address lacks {missing}: {address!r}"

    @pytest.mark.req("REQ-14")
    def test_tc4_4_order_totals_add_up(
        self, driver: WebDriver, logged_in: TestUser, page_timing: RecordTiming
    ) -> None:
        """Logged in, products 1 and 2 in the cart, Proceed To Checkout.

        Expected: each row's price x quantity = row total; "Total Amount" = sum of the rows.
        """
        page = go_to_checkout(driver, 1, 2)
        page_timing("TC4.4")

        rows = page.rows()
        total = page.total_amount()
        wrong = [r for r in rows if r.price * r.quantity != r.total]

        assert len(rows) == 2, f"review shows {rows}"
        assert not wrong, f"rows where price x quantity != total: {wrong}"
        assert total == sum(r.total for r in rows), f"Total Amount {total}, rows {rows}"

    @pytest.mark.req("REQ-15")
    def test_tc4_5_payment_requires_card(
        self, driver: WebDriver, logged_in: TestUser, page_timing: RecordTiming
    ) -> None:
        """Logged in, checkout, Place Order, leave every card field empty, click Pay.

        Expected: the form is not submitted; still on /payment, no "Order Placed!".
        """
        go_to_checkout(driver, 1).place_order()
        page_timing("TC4.5")
        payment = PaymentPage(driver)

        navigated = payment.try_pay()

        assert not navigated, f"empty card form was submitted; now on {payment.path}"
        assert payment.path == "/payment", f"ended on {payment.path}"
        assert payment.order_placed_text() is None, "order placed without card details"
