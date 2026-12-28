import re

import pytest
from playwright.sync_api import Page, expect

ALL_PRODUCTS = ["Falcon 9", "Proton Rocket", "Proton-M", "Saturn V", "Falcon Heavy"]
CHEAPEST_FIRST = ["Proton-M", "Falcon 9", "Saturn V", "Falcon Heavy", "Proton Rocket"]


def product_names(page: Page):
    return page.get_by_role("main").get_by_role("heading", level=2)


class TestShop:
    def test_lists_every_product(self, page: Page) -> None:
        page.goto("/")
        expect(product_names(page)).to_have_text(ALL_PRODUCTS)

    def test_sorts_by_price_low_to_high(self, page: Page) -> None:
        page.goto("/")
        page.get_by_role("combobox", name="Shop order").first.select_option(
            label="Sort by price: low to high"
        )
        expect(product_names(page)).to_have_text(CHEAPEST_FIRST)

    def test_search_returns_only_matching_products(self, page: Page) -> None:
        page.goto("/")
        search = page.get_by_role("searchbox", name="Search for:").first
        search.fill("Falcon")
        search.press("Enter")
        expect(product_names(page)).to_have_text(["Falcon Heavy", "Falcon 9"])

    def test_search_with_no_match_says_so(self, page: Page) -> None:
        page.goto("?s=no-such-rocket&post_type=product")
        expect(page.get_by_text("No products were found matching your selection.")).to_be_visible()

    @pytest.mark.xfail(
        raises=AssertionError,
        reason="Site defect: search finds 2 products, but the count below them says 4.",
    )
    def test_search_counts_agree_with_the_products_listed(self, page: Page) -> None:
        page.goto("?s=Falcon&post_type=product")
        expect(product_names(page)).to_have_count(2)
        expect(page.get_by_text(re.compile("^Showing all"))).to_have_text(
            ["Showing all 2 results"] * 2, timeout=5000
        )
