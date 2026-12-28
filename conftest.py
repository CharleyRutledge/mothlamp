import json
import time
from pathlib import Path

import pytest
import vault
from playwright.sync_api import expect

expect.set_options(timeout=15_000)

_results: dict[str, dict] = {}


@pytest.fixture(autouse=True)
def no_known_passwords() -> None:
    vault.clear()


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--report-json", help="write the results to this file")


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    result = _results.setdefault(
        report.nodeid,
        {"test": report.nodeid, "outcome": "passed", "seconds": 0.0, "note": "", "ran_at": time.time()},
    )
    result["seconds"] += report.duration
    if report.failed:
        result["outcome"] = "failed"
        result["note"] = report.longreprtext[-3000:]
    elif report.skipped:
        result["outcome"] = "skipped"
        result["note"] = report.longrepr[2].removeprefix("Skipped: ")


def pytest_sessionfinish(session: pytest.Session) -> None:
    path = session.config.getoption("--report-json")
    if path and not hasattr(session.config, "workerinput"):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(sorted(_results.values(), key=lambda r: r["test"])))
