import re
from urllib.parse import urlparse

PAYING = re.compile(
    r"\b(place|submit|confirm|complete|send)\b.{0,15}\b(order|purchase|payment)\b"
    r"|^\W*(pay\b(?! (monthly|yearly|annually|later))|purchase\b|donate\b)"
    r"|\b(buy (it )?now|order now|pay now|pay and|and pay)\b",
    re.I,
)
DELETING = re.compile(r"\b(delete|erase|destroy|deactivate|close (my |your )?account|remove account)\b", re.I)
PAYING_ADDRESS = re.compile(
    r"(^|[/_=-])(checkout|place[-_]?order|orders?|payments?|pay|purchase|charges?|donate)([/_?&.=-]|$)", re.I
)
DELETING_ADDRESS = re.compile(r"(^|[/_=-])(delete|destroy|deactivate|erase)([/_?&.=-]|$)", re.I)
BASKET = re.compile(r"cart|basket|wishlist", re.I)
WHY = (
    "Mothlamp does not {what}, so it stopped this. That is a limit of the tester and not a fault of the "
    "site. If the scenario needs it, finish as blocked."
)


def host_of(address: str) -> str:
    try:
        parts = urlparse(address)
        host = (parts.hostname or "").removeprefix("www.")
        usual = {"http": 80, "https": 443}.get(parts.scheme)
        return host if parts.port in (None, usual) else f"{host}:{parts.port}"
    except ValueError:
        return ""


def forbidden_control(role: str, name: str, may_delete: bool) -> str:
    if role == "link":
        return ""
    if PAYING.search(name):
        return WHY.format(what="place orders or pay")
    if DELETING.search(name) and not may_delete:
        return WHY.format(what="delete things unless you ask for that")
    return ""


def forbidden_request(method: str, address: str, may_delete: bool) -> str:
    if method in ("GET", "HEAD", "OPTIONS"):
        return ""
    parts = urlparse(address)
    target = f"{parts.path}?{parts.query}"
    if PAYING_ADDRESS.search(target) and method != "DELETE":
        return WHY.format(what="place orders or pay")
    removing = method == "DELETE" or DELETING_ADDRESS.search(target)
    if removing and not may_delete and not BASKET.search(target):
        return WHY.format(what="delete things unless you ask for that")
    return ""
