import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import agent
import audit
import pytest
import vault
from playwright.sync_api import Browser

BUY = "<button onclick=\"fetch('/bought')\">Buy</button>"
HOME = """<title>Home</title><h1>Home</h1><a href='/out'>Out</a> <a href='/two'>Two</a>
<button onclick="fetch('/api/orders', {method: 'POST'})">Continue</button>
<button onclick="fetch('/bought')">Place order</button>
<label>Password <input type=password></label>"""


class Site:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages, self.asked_for = pages, []
        site = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *arguments) -> None:
                pass

            def do_GET(self) -> None:
                site.asked_for.append(self.path)
                body = site.pages.get(self.path.split("?")[0], "")
                self.send_response(302 if body.startswith("http") else 200)
                self.send_header(
                    "Location" if body.startswith("http") else "Content-Type", body or "text/html"
                )
                if not body.startswith("http"):
                    self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"" if body.startswith("http") else body.encode())

            do_POST = do_GET

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://localhost:{self.server.server_port}"


@pytest.fixture
def sites() -> Iterator[tuple[Site, Site]]:
    other = Site({"/x": f"<title>Other</title><h1>Other site</h1>{BUY}", "/home": "<a href='/in'>In</a>"})
    other.pages["/in"] = "<h1>Inner page</h1>"
    mine = Site({"/": HOME, "/two": "<h1>Two</h1>", "/out": f"{other.url}/x", "/moved": f"{other.url}/home"})
    yield mine, other
    mine.server.shutdown()
    other.server.shutdown()


class Claude:
    def __init__(self, *calls: tuple[str, dict]) -> None:
        self.calls, self.requests = list(calls), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request) -> SimpleNamespace:
        self.requests.append(request)
        name, given = self.calls.pop(0)
        block = SimpleNamespace(type="tool_use", id="call", name=name, input=given)
        return SimpleNamespace(stop_reason="tool_use", content=[block])


def click(name: str, role: str = "button") -> tuple[str, dict]:
    return "click", {"role": role, "name": name}


def check(text: str, how: str = "check_text") -> tuple[str, dict]:
    return how, {"text": text}


def finish(result: str) -> tuple[str, dict]:
    return "finish", {"result": result, "summary": "Done.", "learned": ""}


def run(browser: Browser, out: Path, url: str, *calls: tuple[str, dict], scenario: str = "Look"):
    item = {"name": "", "url": url, "scenario": scenario}
    return agent.run_one(browser, Claude(*calls), item, out, out / "history.jsonl")


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(agent, "TIMEOUT_MS", 1500)


def test_a_redirect_to_another_website_is_not_followed(browser: Browser, sites, tmp_path: Path) -> None:
    mine, other = sites
    calls = [click("Out", "link"), check(f"{other.url}/x", "check_url"), click("Buy"), finish("passed")]
    outcome = run(browser, tmp_path, mine.url, *calls)

    assert [step.ok for step in outcome.steps] == [True, True, False]
    assert "/bought" not in other.asked_for


def test_an_address_that_moves_to_another_host_can_be_tested(browser: Browser, sites, tmp_path: Path) -> None:
    mine, _ = sites
    calls = [click("In", "link"), check("Inner page"), finish("passed")]

    assert run(browser, tmp_path, f"{mine.url}/moved", *calls).verdict == "passed"


def test_capital_letters_in_the_address_are_accepted(browser: Browser, sites, tmp_path: Path) -> None:
    address = sites[0].url.replace("localhost", "LOCALHOST")
    calls = [click("Two", "link"), check("Two"), finish("passed")]

    assert run(browser, tmp_path, address, *calls).verdict == "passed"


@pytest.mark.parametrize("button", ["Place order", "Continue"])
def test_an_order_is_stopped_and_not_called_a_fault(
    browser: Browser, sites, tmp_path: Path, button: str
) -> None:
    mine, _ = sites
    outcome = run(browser, tmp_path, mine.url, click(button), finish("failed"), scenario="Buy it")

    assert outcome.verdict == "could not check"
    assert not {"/bought", "/api/orders"} & set(mine.asked_for)
    assert button not in (tmp_path / "test_scenario.py").read_text()
    assert not outcome.seen.failed


def test_a_password_is_never_saved_but_can_be_replayed(browser: Browser, sites, tmp_path: Path) -> None:
    fill = ("fill", {"label": "Password", "text": "opensesame"})
    calls = [fill, check("Home"), finish("passed")]
    scenario = "log in as jane / opensesame"
    run(browser, tmp_path, f"{sites[0].url}/?token=abc12345", *calls, scenario=scenario)

    for file in tmp_path.iterdir():
        assert b"opensesame" not in file.read_bytes(), file.name
        assert b"abc12345" not in file.read_bytes(), file.name
    saved = agent.json.loads((tmp_path / "replay.json").read_text())
    assert agent.replay(browser, saved, tmp_path / "again").verdict == "passed"
    assert "opensesame" not in (tmp_path / "again" / "report.html").read_text()
    vault.clear()
    assert vault.missing(agent.json.dumps(saved)) == [1, 2]


def test_one_test_does_not_hide_words_in_the_next(browser: Browser, sites, tmp_path: Path) -> None:
    fill = ("fill", {"label": "Password", "text": "wrong"})
    run(browser, tmp_path, sites[0].url, fill, finish("blocked"), scenario="use password wrong")
    item = {"name": "wrong-heading", "url": sites[0].url, "scenario": "See the wrong heading"}
    agent.run_one(browser, Claude(finish("blocked")), item, tmp_path, tmp_path / "history.jsonl")

    assert '"wrong-heading"' in (tmp_path / "history.jsonl").read_text().splitlines()[-1]


def test_a_pass_needs_the_last_check_to_succeed(browser: Browser, sites, tmp_path: Path) -> None:
    mine, _ = sites
    assert (
        run(browser, tmp_path, mine.url, check("Home"), check("Nope"), finish("passed")).verdict != "passed"
    )
    gone = check("Nope", "check_gone")
    assert run(browser, tmp_path, mine.url, check("Home"), gone, finish("passed")).verdict == "passed"


def test_a_saved_test_does_not_pass_when_the_run_did_not(browser: Browser, sites, tmp_path: Path) -> None:
    mine, _ = sites
    run(browser, tmp_path, mine.url, check("Nope"), finish("failed"))
    assert "'Nope'" in (tmp_path / "test_scenario.py").read_text()
    run(browser, tmp_path, mine.url, check("Home"), finish("blocked"))
    assert "pytest.skip(" in (tmp_path / "test_scenario.py").read_text()


def test_exploring_leaves_out_other_websites(browser: Browser, sites) -> None:
    mine, _ = sites
    site = audit.explore(browser, mine.url, 10, lambda line: None)

    assert [page["title"] for page in site.pages] == ["Home", ""]
    assert any("another website" in line for line in site.skipped)


def test_a_long_page_can_be_read_in_parts(browser: Browser, sites, tmp_path: Path) -> None:
    mine, _ = sites
    mine.pages["/"] = "".join(f"<p>line {n} of filler text</p>" for n in range(900)) + "<h2>The very end</h2>"
    calls = [("read_part", {"part": 99}), check("The very end"), finish("passed")]
    claude = Claude(*calls)
    item = {"name": "", "url": mine.url, "scenario": "Look"}
    outcome = agent.run_one(browser, claude, item, tmp_path, tmp_path / "history.jsonl")

    sent = claude.requests[-1]["messages"]
    assert "part 1 of" in sent[0]["content"]
    assert "The very end" not in sent[0]["content"]
    assert "The very end" in sent[2]["content"][0]["content"]
    assert outcome.verdict == "passed"


def test_the_page_title_can_be_checked(browser: Browser, sites, tmp_path: Path) -> None:
    mine, _ = sites
    mine.pages["/"] = "<title>Lamps (new) - Wick</title><h1>Hello</h1>"
    right = ("check_title", {"text": "Lamps (new)"})
    assert run(browser, tmp_path, mine.url, right, finish("passed")).verdict == "passed"
    code = (tmp_path / "test_scenario.py").read_text()
    assert "document.title.includes" in code

    wrong = ("check_title", {"text": "Candles"})
    assert run(browser, tmp_path, mine.url, wrong, finish("failed")).verdict == "failed"
    assert "Candles" in (tmp_path / "test_scenario.py").read_text()


def test_results_of_an_earlier_site_are_set_aside(tmp_path: Path) -> None:
    out = tmp_path / "everything"
    for text in ("first", "second"):
        audit.set_aside(out)
        out.mkdir()
        (out / "report.html").write_text(text)
    audit.set_aside(out)

    assert not out.exists()
    assert (tmp_path / "everything-previous" / "report.html").read_text() == "second"
