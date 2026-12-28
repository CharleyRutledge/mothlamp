import re

import pytest
from playwright.sync_api import Page, expect


@pytest.fixture
def cart_with_falcon_9(page: Page) -> Page:
    page.goto("/")
    page.get_by_role("link", name="Add “Falcon 9” to your cart").click()
    expect(page.get_by_role("main").get_by_role("link", name=re.compile("View cart"))).to_be_visible()
    page.goto("cart/")
    return page
