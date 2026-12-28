import base64
import contextlib
import json
import os
import socket
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Browser, Error, Page, Playwright, expect

expect.set_options(timeout=15_000)

_results: dict[str, dict] = {}
DEFAULT_SCREEN = "laptop=1280x720"
FLOATING_BAR_HIDDEN = ".storefront-handheld-footer-bar { display: none !important; }"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--report-json", help="write results and screenshots to this file")
    parser.addoption("--screen", default=DEFAULT_SCREEN, help="screen to emulate, as name=WIDTHxHEIGHT")


def parse_screen(value: str) -> tuple[str, int, int]:
    name, _, size = value.partition("=")
    width, _, height = size.partition("x")
    return name, int(width), int(height)


@pytest.fixture(scope="session")
def screen(request: pytest.FixtureRequest) -> tuple[str, int, int]:
    return parse_screen(request.config.getoption("--screen"))


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict, screen: tuple[str, int, int], browser_name: str) -> dict:
    if os.environ.get("LIGHTPANDA"):
        return browser_context_args
    _, width, height = screen
    touch = min(width, height) < 600
    viewport = {"width": width, "height": height}
    mobile = {} if browser_name == "firefox" else {"is_mobile": touch}
    return {**browser_context_args, "viewport": viewport, "has_touch": touch, **mobile}


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session")
def browser(request: pytest.FixtureRequest, playwright: Playwright) -> Iterator[Browser]:
    if not os.environ.get("LIGHTPANDA"):
        launched = request.getfixturevalue("launch_browser")()
        yield launched
        launched.close()
        return

    import lightpanda

    port = _free_port()
    command = [
        str(Path(lightpanda.__file__).with_name("lightpanda")),
        "serve",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
    ]
    if proxy := os.environ.get("HTTPS_PROXY"):
        command += ["--http-proxy", proxy]
    server = subprocess.Popen(
        command,
        env={**os.environ, "LIGHTPANDA_DISABLE_TELEMETRY": "true"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)
        connected = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
        yield connected
        connected.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


def settle(page: Page) -> None:
    with contextlib.suppress(Error):
        page.wait_for_load_state("networkidle", timeout=10000)
        page.wait_for_function("!document.querySelector('.blockOverlay')", timeout=10000)


def accessibility_problems(page: Page) -> list[dict]:
    try:
        violations = Axe().run(page).response["violations"]
    except Error as error:
        return [{"id": "scan-failed", "impact": "unknown", "help": error.message[:200], "count": 0}]
    return [
        {"id": v["id"], "impact": v["impact"] or "unknown", "help": v["help"], "count": len(v["nodes"])}
        for v in violations
    ]


@pytest.fixture(autouse=True)
def _report_screen(request: pytest.FixtureRequest) -> None:
    name = parse_screen(request.config.getoption("--screen"))[0]
    request.node.user_properties.append(("screen", name))


def load_seconds(page: Page) -> float:
    script = "performance.getEntriesByType('navigation')[0]?.duration || 0"
    with contextlib.suppress(Error):
        return round(page.evaluate(script) / 1000, 3)
    return 0.0


@pytest.fixture(autouse=True)
def _report_screenshot(request: pytest.FixtureRequest) -> Iterator[None]:
    wanted = (
        request.config.getoption("--report-json")
        and not os.environ.get("LIGHTPANDA")
        and "page" in request.fixturenames
    )
    page = request.getfixturevalue("page") if wanted else None
    yield
    if not page:
        return
    settle(page)
    request.node.user_properties.append(("load_seconds", load_seconds(page)))
    if request.getfixturevalue("browser_name") == "chromium":
        image = page.screenshot(
            type="jpeg", quality=60, full_page=True, animations="disabled", style=FLOATING_BAR_HIDDEN
        )
        request.node.user_properties.append(("screenshot", base64.b64encode(image).decode()))
        request.node.user_properties.append(("accessibility", accessibility_problems(page)))


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    result = _results.setdefault(
        report.nodeid,
        {"test": report.nodeid, "outcome": "passed", "seconds": 0.0, "note": "", "ran_at": time.time()},
    )
    result["seconds"] += report.duration
    if hasattr(report, "wasxfail"):
        if report.when == "call":
            result["outcome"] = "known defect" if report.skipped else "unexpectedly passed"
            result["note"] = report.wasxfail.removeprefix("reason: ")
    elif report.failed:
        result["outcome"] = "failed"
        result["note"] = report.longreprtext[-3000:]
    elif report.skipped:
        result["outcome"] = "skipped"
        result["note"] = report.longrepr[2].removeprefix("Skipped: ")
    for name, value in report.user_properties:
        if name in ("screenshot", "accessibility", "screen", "load_seconds"):
            result[name] = value


def pytest_sessionfinish(session: pytest.Session) -> None:
    path = session.config.getoption("--report-json")
    if path and not hasattr(session.config, "workerinput"):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(sorted(_results.values(), key=lambda r: r["test"])))
