"""/products: search box, product cards, Category and Brands sidebars."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar

from selenium.webdriver.common.by import By

from vv.pages.base_page import BasePage, Locator, parse_price


@dataclass(frozen=True, slots=True)
class ProductCard:
    product_id: int
    name: str
    price: int


class ProductsPage(BasePage):
    PATH: ClassVar[str] = "/products"

    SEARCH_INPUT: ClassVar[Locator] = (By.ID, "search_product")
    SEARCH_BUTTON: ClassVar[Locator] = (By.ID, "submit_search")
    TITLE: ClassVar[Locator] = (By.CSS_SELECTOR, ".features_items h2.title")
    CARDS: ClassVar[Locator] = (By.CSS_SELECTOR, ".features_items .single-products")
    CARD_NAME: ClassVar[Locator] = (By.CSS_SELECTOR, ".productinfo p")
    CARD_PRICE: ClassVar[Locator] = (By.CSS_SELECTOR, ".productinfo h2")
    CARD_ADD: ClassVar[Locator] = (By.CSS_SELECTOR, ".productinfo a.add-to-cart")

    def search(self, keyword: str) -> None:
        """Search for ``keyword``; leads to /products?search=<keyword>."""
        self.type_into(self.SEARCH_INPUT, keyword)
        self.click_and_wait_for_navigation(self.SEARCH_BUTTON)

    def title(self) -> str:
        return self.find(self.TITLE).text.strip()

    def cards(self) -> list[ProductCard]:
        """Every product card on the page ([] when the grid is empty)."""
        result = []
        for card in self.driver.find_elements(*self.CARDS):
            add = card.find_element(*self.CARD_ADD)
            result.append(
                ProductCard(
                    product_id=int(add.get_attribute("data-product-id") or 0),
                    name=card.find_element(*self.CARD_NAME).text.strip(),
                    price=parse_price(card.find_element(*self.CARD_PRICE).text),
                )
            )
        return result

    def text_besides_cards(self) -> str:
        """Visible text of the product area minus its title and the cards' own text.

        Empty when the grid shows nothing but products; holds any 'no results' message.
        """
        area = self.find((By.CSS_SELECTOR, ".features_items")).text
        for part in [self.title(), *(c.text for c in self.driver.find_elements(*self.CARDS))]:
            area = area.replace(part, "", 1)
        return area.strip()

    # sidebar ---------------------------------------------------------------

    @staticmethod
    def _category_toggle(parent: str) -> Locator:
        return (By.CSS_SELECTOR, f"#accordian a[href='#{parent}']")

    @staticmethod
    def _category_link(category_id: int) -> Locator:
        return (By.CSS_SELECTOR, f"#accordian a[href='/category_products/{category_id}']")

    @staticmethod
    def _brand_link(brand: str) -> Locator:
        return (By.CSS_SELECTOR, f".brands-name a[href='/brand_products/{brand}']")

    def open_category(self, parent: str, category_id: int) -> None:
        """Sidebar Category: expand ``parent`` (e.g. 'Women'), click the sub-category."""
        self.clickable(self._category_toggle(parent)).click()
        self.clickable(self._category_link(category_id))
        self.click_and_wait_for_navigation(self._category_link(category_id))

    def brand_count(self, brand: str) -> int:
        """The count the Brands sidebar shows next to ``brand``, e.g. '(6) Polo' -> 6."""
        text = self.find(self._brand_link(brand)).text
        match = re.search(r"\((\d+)\)", text)
        if match is None:
            raise ValueError(f"no count in brand link {text!r}")
        return int(match.group(1))

    def open_brand(self, brand: str) -> None:
        self.click_and_wait_for_navigation(self._brand_link(brand))
