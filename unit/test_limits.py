import limits
import pytest


@pytest.mark.parametrize(
    "name", ["Place order", "Pay $20", "Buy now", "Confirm purchase", "Complete my order"]
)
def test_paying_is_always_stopped(name: str) -> None:
    assert limits.forbidden_control("button", name, True)


@pytest.mark.parametrize(
    "name", ["Add to cart", "Remove item", "Pay monthly", "Orders", "Order history", "Send"]
)
def test_ordinary_buttons_are_not_stopped(name: str) -> None:
    assert not limits.forbidden_control("button", name, False)


def test_deleting_is_stopped_unless_it_was_asked_for() -> None:
    assert limits.forbidden_control("button", "Delete account", False)
    assert not limits.forbidden_control("button", "Delete note", True)
    assert limits.forbidden_request("DELETE", "https://a.test/api/notes/1", False)
    assert not limits.forbidden_request("DELETE", "https://a.test/api/notes/1", True)
    assert not limits.forbidden_request("DELETE", "https://a.test/cart/items/1", False)


def test_requests_that_pay_or_order_are_stopped() -> None:
    assert limits.forbidden_request("POST", "https://a.test/?wc-ajax=checkout", True)
    assert limits.forbidden_request("POST", "https://a.test/api/orders", True)
    assert not limits.forbidden_request("GET", "https://a.test/api/orders", False)
    assert not limits.forbidden_request("POST", "https://a.test/?wc-ajax=add_to_cart", False)
    assert not limits.forbidden_request("POST", "https://a.test/contact", False)


def test_the_same_site_can_be_written_in_several_ways() -> None:
    same = [
        "https://Shop.test/",
        "http://shop.test",
        "https://www.shop.test:443/a",
        "https://me:pw@shop.test/",
    ]
    assert {limits.host_of(address) for address in same} == {"shop.test"}
    assert limits.host_of("https://shop.test:8080/") != "shop.test"
    assert limits.host_of("https://shop.test.evil.test/") != "shop.test"
