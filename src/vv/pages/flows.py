"""Multi-page set-up steps that several tests share. Each step goes through the page objects."""

from __future__ import annotations

from dataclasses import dataclass

from selenium.webdriver.remote.webdriver import WebDriver

from vv import config
from vv.pages.cart_page import CartPage
from vv.pages.checkout_page import CheckoutPage
from vv.pages.payment_page import PaymentPage
from vv.pages.product_page import ProductPage


def fill_cart(driver: WebDriver, *product_ids: int) -> CartPage:
    """Add one of each product from its detail page, then open the cart."""
    product = ProductPage(driver)
    for product_id in product_ids:
        product.open_product(product_id)
        product.add_to_cart()
        product.continue_shopping()
    return CartPage(driver).open()


def go_to_checkout(driver: WebDriver, *product_ids: int) -> CheckoutPage:
    """Logged in: fill the cart and Proceed To Checkout; ends on /checkout."""
    fill_cart(driver, *product_ids).checkout()
    return CheckoutPage(driver)


@dataclass(frozen=True, slots=True)
class PlacedOrder:
    page: PaymentPage
    total: int
    """'Total Amount' shown on /checkout before paying."""


def place_order(driver: WebDriver, *product_ids: int) -> PlacedOrder:
    """Logged in: checkout, pay with the invented test card; ends on /payment_done/<n>."""
    checkout = go_to_checkout(driver, *product_ids)
    total = checkout.total_amount()
    checkout.place_order()
    payment = PaymentPage(driver)
    payment.fill_card(config.TEST_CARD)
    payment.pay()
    return PlacedOrder(page=payment, total=total)
