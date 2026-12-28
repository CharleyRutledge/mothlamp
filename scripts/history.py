import json
from pathlib import Path

KEPT_RUNS = 30
PASSES = {"passed", "known defect"}
FAILURES = {"failed", "unexpectedly passed"}


def key(browser: str, result: dict) -> str:
    return " | ".join((browser, result.get("screen", ""), result["test"]))


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def add_run(history: list[dict], runs: dict[str, list[dict]], when: str) -> list[dict]:
    fresh = {
        key(browser, result): result["outcome"]
        for browser, results in runs.items()
        for result in results
        if not result.get("cached")
    }
    if not fresh:
        return history
    return [*history, {"when": when, "results": fresh}][-KEPT_RUNS:]


def flaky(history: list[dict]) -> list[tuple[str, int, int]]:
    counts: dict[str, list[int]] = {}
    for run in history:
        for name, outcome in run["results"].items():
            passed_failed = counts.setdefault(name, [0, 0])
            passed_failed[0] += outcome in PASSES
            passed_failed[1] += outcome in FAILURES
    return sorted((name, p, f) for name, (p, f) in counts.items() if p and f)
