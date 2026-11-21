"""TS3 Cart (brief B3): add, add twice, invalid quantities, remove."""

from __future__ import annotations

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.pages.cart_page import CartPage, CartRow
from vv.pages.flows import fill_cart
from vv.pages.product_page import ProductPage
from vv.utils.timing_log import RecordTiming


@pytest.mark.functional
class TestTS3Cart:
    @pytest.mark.req("REQ-10")
    def test_tc3_1_add_one_item(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Add product 1 (Blue Top, Rs. 500) from its page and click View Cart.

        Expected: modal "Added!"; the cart holds one row: Blue Top, Rs. 500, quantity 1,
        total Rs. 500.
        """
        product = ProductPage(driver).open_product(1)
        modal = product.add_to_cart()
        product.view_cart()
        page_timing("TC3.1")

        rows = CartPage(driver).rows()

        assert "Added!" in modal, f"modal says {modal!r}"
        assert rows == [CartRow(1, "Blue Top", 500, 1, 500)], f"cart is {rows}"

    @pytest.mark.req("REQ-10")
    def test_tc3_2_add_same_item_twice(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Add product 2 (Men Tshirt, Rs. 400) twice from its page.

        Expected: one row with quantity 2 and total Rs. 800.
        """
        product = ProductPage(driver).open_product(2)
        product.add_to_cart()
        product.continue_shopping()
        product.add_to_cart()
        product.view_cart()
        page_timing("TC3.2")

        rows = CartPage(driver).rows()

        assert [(r.product_id, r.quantity, r.total) for r in rows] == [(2, 2, 800)], (
            f"cart is {rows}"
        )

    @pytest.mark.req("REQ-11")
    def test_tc3_3_quantity_zero_rejected(self, driver: WebDriver) -> None:
        """Set quantity 0 on product 1 and click Add to cart.

        Expected: rejected; the cart holds no row for product 1.
        """
        product = ProductPage(driver).open_product(1)
        product.set_quantity("0")
        modal = product.try_add_to_cart()

        rows = CartPage(driver).open().rows()

        assert not [r for r in rows if r.product_id == 1], (
            f"quantity 0 was accepted (modal: {modal!r}); cart: {rows}"
        )

    @pytest.mark.req("REQ-11")
    def test_tc3_4_negative_quantity_rejected(
        self, driver: WebDriver, page_timing: RecordTiming
    ) -> None:
        """Set quantity -3 on product 1, click Add to cart, open the cart.

        Expected: the cart never shows a quantity below 1 or a negative total.
        """
        product = ProductPage(driver).open_product(1)
        product.set_quantity("-3")
        product.try_add_to_cart()
        cart = CartPage(driver).open()
        page_timing("TC3.4")

        bad = [r for r in cart.rows() if r.quantity < 1 or r.total < 0]

        assert not bad, f"cart shows invalid rows: {bad}"

    @pytest.mark.req("REQ-12")
    def test_tc3_5_remove_item(self, driver: WebDriver) -> None:
        """Add product 1, open the cart, click its delete button.

        Expected: the row is removed and "Cart is empty!" is shown.
        """
        cart = fill_cart(driver, 1)
        cart.delete(1)
        cart.wait_empty()

        assert cart.is_empty(), "'Cart is empty!' not shown"
        assert cart.rows() == [], "a row is still in the cart"
