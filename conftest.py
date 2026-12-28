import base64
import json
import os
import socket
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

import lightpanda
import pytest
from playwright.sync_api import Browser, Playwright

_results: dict[str, dict] = {}


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--report-json", help="write results and screenshots to this file")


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


@pytest.fixture(autouse=True)
def _report_screenshot(request: pytest.FixtureRequest) -> Iterator[None]:
    wanted = (
        request.config.getoption("--report-json")
        and not os.environ.get("LIGHTPANDA")
        and "page" in request.fixturenames
    )
    page = request.getfixturevalue("page") if wanted else None
    yield
    if page:
        image = page.screenshot(type="jpeg", quality=60, full_page=True)
        request.node.user_properties.append(("screenshot", base64.b64encode(image).decode()))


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
        if name == "screenshot":
            result["screenshot"] = value


def pytest_sessionfinish(session: pytest.Session) -> None:
    path = session.config.getoption("--report-json")
    if path and not hasattr(session.config, "workerinput"):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(sorted(_results.values(), key=lambda r: r["test"])))
