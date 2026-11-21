"""TS2 Product search and filter (brief B2): keyword search, no-match search, category, brand."""

from __future__ import annotations

import re

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from vv.pages.product_page import ProductPage
from vv.pages.products_page import ProductsPage
from vv.utils.timing_log import RecordTiming

NO_MATCH_MESSAGE = re.compile(r"\bno\b.*\b(products?|results?|match)|not found|nothing", re.I)


@pytest.mark.functional
class TestTS2SearchFilter:
    @staticmethod
    def _search(driver: WebDriver, page_timing: RecordTiming, tc: str, keyword: str) -> None:
        page = ProductsPage(driver).open()
        page.search(keyword)
        page_timing(tc)

        title = page.title()
        names = [card.name for card in page.cards()]
        misses = [n for n in names if keyword.lower() not in n.lower()]

        assert title.upper() == "SEARCHED PRODUCTS", f"title is {title!r}"
        assert names, "no products found"
        assert not misses, f"{len(misses)} of {len(names)} names lack {keyword!r}: {misses}"

    @pytest.mark.req("REQ-06")
    def test_tc2_1_search_jeans(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Search for 'jeans'.

        Expected: title "SEARCHED PRODUCTS", at least one card, every card name contains
        "jeans" (case-insensitive).
        """
        self._search(driver, page_timing, "TC2.1", "jeans")

    @pytest.mark.req("REQ-06")
    def test_tc2_2_search_top(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Search for 'top'.

        Expected: title "SEARCHED PRODUCTS", at least one card, every card name contains
        "top" (case-insensitive).
        """
        self._search(driver, page_timing, "TC2.2", "top")

    @pytest.mark.req("REQ-07")
    def test_tc2_3_no_match_message(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Search for a keyword no product has ('xqzvwplkjh').

        Expected: no cards, and a message telling the user that no products match.
        """
        page = ProductsPage(driver).open()
        page.search("xqzvwplkjh")
        page_timing("TC2.3")

        cards = page.cards()
        message = page.text_besides_cards()

        assert not cards, f"{len(cards)} products shown for a nonsense keyword"
        assert NO_MATCH_MESSAGE.search(message), f"no 'no results' message (text: {message!r})"

    @pytest.mark.req("REQ-08")
    def test_tc2_4_category_women_dress(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Sidebar Category -> Women -> Dress.

        Expected: heading "WOMEN - DRESS PRODUCTS"; every product's page shows
        "Category: Women > Dress".
        """
        page = ProductsPage(driver).open()
        page.open_category("Women", 1)
        page_timing("TC2.4")

        title = page.title()
        cards = page.cards()
        product = ProductPage(driver)
        wrong = {
            c.name: cat
            for c in cards
            if (cat := product.open_product(c.product_id).category()) != "Women > Dress"
        }

        assert title.upper() == "WOMEN - DRESS PRODUCTS", f"title is {title!r}"
        assert cards, "no products in the category"
        assert not wrong, f"products from other categories: {wrong}"

    @pytest.mark.req("REQ-09")
    def test_tc2_5_brand_polo(self, driver: WebDriver, page_timing: RecordTiming) -> None:
        """Sidebar Brands -> Polo.

        Expected: heading "BRAND - POLO PRODUCTS"; as many cards as the sidebar count; every
        product's page shows "Brand: Polo".
        """
        page = ProductsPage(driver).open()
        sidebar_count = page.brand_count("Polo")
        page.open_brand("Polo")
        page_timing("TC2.5")

        title = page.title()
        cards = page.cards()
        product = ProductPage(driver)
        wrong = {
            c.name: brand
            for c in cards
            if (brand := product.open_product(c.product_id).brand()) != "Polo"
        }

        assert title.upper() == "BRAND - POLO PRODUCTS", f"title is {title!r}"
        assert len(cards) == sidebar_count, f"{len(cards)} cards, sidebar says {sidebar_count}"
        assert not wrong, f"products of other brands: {wrong}"
