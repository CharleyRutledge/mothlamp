import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import vault
from playwright.sync_api import Error, Page

SECRET = re.compile(r"token|key|secret|passw|auth|session|sig|code", re.I)
HIDDEN = "REDACTED"
STOPPED = "ERR_BLOCKED_BY_CLIENT"


def redact(url: str) -> str:
    parts = urlparse(url)
    if "@" in parts.netloc:
        parts = parts._replace(netloc=parts.netloc.rpartition("@")[2])
    query = [(name, HIDDEN if SECRET.search(name) else value) for name, value in parse_qsl(parts.query, True)]
    return vault.hide(urlunparse(parts._replace(query=urlencode(query))))


@dataclass
class Watch:
    console: dict[tuple[str, str], None] = field(default_factory=dict)
    failed: dict[tuple[str, str], None] = field(default_factory=dict)
    apis: dict[tuple[str, str], dict] = field(default_factory=dict)

    def attach(self, page: Page) -> None:
        def on_console(message) -> None:
            if message.type == "error" and STOPPED not in message.text:
                self.console[(redact(page.url), vault.hide(message.text[:300]))] = None

        def on_crash(error) -> None:
            self.console[(redact(page.url), vault.hide(f"Uncaught: {error}"[:300]))] = None

        def on_failed(request) -> None:
            reason = request.failure or "failed"
            if "ERR_ABORTED" not in reason and STOPPED not in reason:
                self.failed[(redact(request.url), reason)] = None

        def on_response(response) -> None:
            request = response.request
            if response.status >= 400:
                self.failed[(redact(response.url), f"HTTP {response.status}")] = None
            if request.resource_type in ("xhr", "fetch"):
                try:
                    kind = response.headers.get("content-type", "").split(";")[0]
                except Error:
                    kind = ""
                self.apis[(request.method, request.url)] = {
                    "method": request.method,
                    "url": request.url,
                    "status": response.status,
                    "type": kind,
                }

        page.on("console", on_console)
        page.on("pageerror", on_crash)
        page.on("requestfailed", on_failed)
        page.on("response", on_response)
        page.on("popup", self.attach)

    def add(self, other: "Watch") -> None:
        self.console.update(other.console)
        self.failed.update(other.failed)
        self.apis.update(other.apis)
