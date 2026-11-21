"""TS5 Order confirmation (brief B5): confirmation, invoice, empty cart, guest, continue."""

from __future__ import annotations

from pathlib import Path

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.pages.cart_page import CartPage
from vv.pages.flows import PlacedOrder
from vv.pages.payment_page import PaymentPage
from vv.utils.account_api import TestUser
from vv.utils.driver_factory import wait_for_download
from vv.utils.timing_log import RecordTiming


@pytest.mark.functional
class TestTS5OrderConfirmation:
    @pytest.mark.req("REQ-16")
    def test_tc5_1_order_confirmed(
        self, placed_order: PlacedOrder, page_timing: RecordTiming
    ) -> None:
        """Logged in, checkout product 1, pay with the test card.

        Expected: "ORDER PLACED!" and "Congratulations! Your order has been confirmed!".
        """
        page_timing("TC5.1")
        page = placed_order.page

        heading = page.wait_order_placed()

        assert heading.upper() == "ORDER PLACED!", f"heading is {heading!r}"
        assert page.has_confirmation_message(), "no 'your order has been confirmed' message"

    @pytest.mark.req("REQ-17")
    def test_tc5_2_invoice_download(
        self,
        driver: WebDriver,
        placed_order: PlacedOrder,
        logged_in: TestUser,
        download_dir: Path,
    ) -> None:
        """After the order, click Download Invoice.

        Expected: a file downloads that names the user and the order total.
        """
        placed_order.page.download_invoice()
        invoice = wait_for_download(driver, download_dir)
        text = invoice.read_text(encoding="utf-8", errors="replace")

        assert logged_in.first_name in text, f"invoice does not name the user: {text!r}"
        assert str(placed_order.total) in text, (
            f"invoice lacks the total {placed_order.total}: {text!r}"
        )

    @pytest.mark.req("REQ-18")
    def test_tc5_3_cart_empty_after_order(
        self, driver: WebDriver, placed_order: PlacedOrder, page_timing: RecordTiming
    ) -> None:
        """After the order, open the cart.

        Expected: "Cart is empty!".
        """
        cart = CartPage(driver).open()
        page_timing("TC5.3")

        rows = cart.rows()

        assert cart.is_empty(), f"cart still holds {rows}"

    @pytest.mark.req("REQ-19")
    def test_tc5_4_no_confirmation_without_order(
        self, driver: WebDriver, page_timing: RecordTiming
    ) -> None:
        """As a guest who placed no order, open /payment_done/0.

        Expected: no order confirmation (a redirect to login or an error instead).
        """
        page = PaymentPage(driver).open("/payment_done/0")
        page_timing("TC5.4")

        heading = page.order_placed_text()

        assert heading is None, f"guest sees {heading!r} at {page.path} without an order"

    @pytest.mark.req("REQ-20")
    def test_tc5_5_continue_still_logged_in(
        self,
        placed_order: PlacedOrder,
        logged_in: TestUser,
        page_timing: RecordTiming,
    ) -> None:
        """After the order, click Continue.

        Expected: the home page; the header still shows "Logged in as <name>".
        """
        page = placed_order.page
        page.continue_shopping()
        page_timing("TC5.5")

        assert page.path == "/", f"ended on {page.path}"
        assert page.logged_in_name() == logged_in.name, "no longer logged in"
