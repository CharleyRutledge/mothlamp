import re

import pytest
from playwright.sync_api import Page, Request, expect


class TestContactForm:
    def test_empty_form_is_not_sent(self, page: Page) -> None:
        page.goto("contact-form/")
        sent: list[Request] = []
        page.on(
            "request", lambda r: sent.append(r) if r.method == "POST" and "contact-form" in r.url else None
        )

        page.get_by_role("button", name="Submit").click()

        expect(page).to_have_url(re.compile("/contact-form/$"))
        assert sent == []

    @pytest.mark.xfail(
        reason="Site defect: Submit on an empty form shows no error messages "
        "(console logs 'Failed to update token')."
    )
    def test_empty_form_explains_what_is_missing(self, page: Page) -> None:
        page.goto("contact-form/")
        page.get_by_role("button", name="Submit").click()
        expect(page.get_by_text("This field is required.").first).to_be_visible()

    def test_badly_formed_email_is_flagged(self, page: Page) -> None:
        page.goto("contact-form/")
        email = page.get_by_role("textbox", name="Email")
        email.fill("not-an-email")
        email.blur()
        expect(page.get_by_text("Please enter a valid email address.")).to_be_visible()


class TestAccount:
    def test_login_form_masks_the_password(self, page: Page) -> None:
        page.goto("my-account/")
        expect(page.get_by_role("button", name="Log in")).to_be_visible()
        expect(page.locator("#password")).to_have_attribute("type", "password")


@pytest.mark.parametrize(
    ("link", "heading"),
    [
        ("Cart", "Cart"),
        ("Contact Form", "Contact Form"),
        ("My account", "My account"),
        ("Promotions", "Promotions"),
    ],
)
def test_main_menu_opens_page(page: Page, link: str, heading: str) -> None:
    page.goto("/")
    page.add_style_tag(content="* { transition: none !important; }")
    menu = page.get_by_role("navigation", name="Primary Navigation")
    toggle = menu.get_by_role("button", name="Menu")
    if toggle.is_visible():
        toggle.click()
    menu.get_by_role("link", name=link, exact=True).first.click()
    expect(page.get_by_role("heading", level=1, name=heading)).to_be_visible()
