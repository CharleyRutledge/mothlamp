import re

from playwright.sync_api import Page, expect


class TestCart:
    def test_added_product_is_priced_with_vat(self, cart_with_falcon_9: Page) -> None:
        page = cart_with_falcon_9
        expect(page.get_by_role("spinbutton", name="Falcon 9 quantity")).to_have_value("1")
        expect(page.get_by_role("row", name=re.compile("^Subtotal"))).to_contain_text("50.00€")
        expect(page.get_by_role("row", name=re.compile("^VAT"))).to_contain_text("10.00€")
        expect(page.get_by_role("row", name=re.compile("^Total"))).to_contain_text("60.00€")

    def test_removing_the_only_product_empties_the_cart(self, cart_with_falcon_9: Page) -> None:
        page = cart_with_falcon_9
        page.get_by_role("link", name="Remove this item").click()
        expect(page.get_by_text("Your cart is currently empty.")).to_be_visible()

    def test_checkout_shows_the_order(self, cart_with_falcon_9: Page) -> None:
        page = cart_with_falcon_9
        page.get_by_role("link", name="Proceed to checkout").click()
        expect(page.get_by_role("heading", name="Billing details")).to_be_visible()
        expect(page.get_by_role("cell", name=re.compile("Falcon 9"))).to_be_visible()
        expect(page.get_by_role("row", name=re.compile("^Total"))).to_contain_text("60.00€")
