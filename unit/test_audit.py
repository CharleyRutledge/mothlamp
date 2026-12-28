import json
from pathlib import Path
from types import SimpleNamespace

import audit
import watch
from playwright.sync_api import Browser

SITE = "https://shop.test/"
HOME = """<title>Shop</title><a href="/about">About</a><a href="/logout">Sign out</a>
<a href="https://elsewhere.test/">Away</a><h1>Shop</h1>
<script>console.error("broken widget"); fetch("/api/items"); fetch("/api/save", {method: "POST"})</script>"""


class Claude:
    def __init__(self) -> None:
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))
        self.calls: list[list] = [
            ("plan", {"checks": [{"name": "Heading", "scenario": "See the Shop heading"}]}),
            ("check_text", {"text": "Shop"}),
            ("finish", {"passed": True, "summary": "The heading is shown."}),
        ]

    def create(self, **request) -> SimpleNamespace:
        name, given = self.calls.pop(0)
        block = SimpleNamespace(type="tool_use", id="call", name=name, input=given)
        return SimpleNamespace(stop_reason="tool_use", content=[block])


def serve(route) -> None:
    if "/api/" in route.request.url:
        route.fulfill(content_type="application/json", body="[]")
    else:
        route.fulfill(content_type="text/html", body=HOME if route.request.url == SITE else "<h1>About</h1>")


class Served:
    def __init__(self, browser: Browser) -> None:
        self.browser = browser

    def new_page(self):
        page = self.browser.new_page()
        page.route("**/*", serve)
        return page

    def new_context(self):
        answer = SimpleNamespace(status=200, headers={"content-type": "application/json"}, text=lambda: "[]")
        request = SimpleNamespace(get=lambda url, timeout: answer)
        return SimpleNamespace(request=request, close=lambda: None)


def test_everything_is_explored_planned_run_and_reported(browser: Browser, tmp_path: Path) -> None:
    said: list[str] = []
    asked: list[int] = []

    code = audit.run(
        Served(browser),
        Claude(),
        SITE,
        tmp_path / "out",
        tmp_path / "history.jsonl",
        "",
        lambda checks, cost: asked.append(len(checks)) or True,
        said.append,
    )

    assert code == 0
    assert asked == [1]
    report = (tmp_path / "out" / "report.html").read_text()
    assert "broken widget" in report
    assert "1 of 1 checks passed" in report
    assert "logout was not opened" in report
    apis = {api["method"]: api for api in json.loads((tmp_path / "out" / "apis.json").read_text())}
    assert apis["GET"]["result"] == "passed"
    assert apis["POST"]["result"] == "not replayed"
    assert "/api/items" in (tmp_path / "out" / "test_api.py").read_text()


def test_saying_no_to_the_plan_runs_nothing(browser: Browser, tmp_path: Path) -> None:
    claude = Claude()
    out = tmp_path / "out"

    audit.run(Served(browser), claude, SITE, out, tmp_path / "h", "", lambda *plan: False, lambda line: None)

    assert not out.exists()
    assert len(claude.calls) == 2


def test_secrets_in_addresses_are_hidden() -> None:
    assert watch.redact("https://a.test/x?token=abc&page=2") == "https://a.test/x?token=REDACTED&page=2"


def test_an_api_that_answers_badly_fails() -> None:
    api = {"status": 200}
    assert audit.judge(api, 500, "", "") == "failed: HTTP 500"
    assert audit.judge(api, 200, "application/json", "<html>") == "failed: not valid JSON"
    assert audit.judge(api, 401, "", "") == "needs sign-in"
