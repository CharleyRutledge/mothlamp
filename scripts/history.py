import json
from pathlib import Path
from statistics import median

KEPT_RUNS = 30
PASSES = {"passed", "known defect"}
FAILURES = {"failed", "unexpectedly passed"}
SAMPLES_NEEDED = 5
SLOW_TIMES = 2
SLOW_EXTRA_SECONDS = 2.0


def key(browser: str, result: dict) -> str:
    return " | ".join((browser, result.get("screen", ""), result["test"]))


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def add_run(history: list[dict], runs: dict[str, list[dict]], when: str) -> list[dict]:
    fresh = [
        (key(browser, result), result)
        for browser, results in runs.items()
        for result in results
        if not result.get("cached")
    ]
    if not fresh:
        return history
    run = {
        "when": when,
        "results": {name: result["outcome"] for name, result in fresh},
        "loads": {name: result["load_seconds"] for name, result in fresh if result.get("load_seconds")},
    }
    return [*history, run][-KEPT_RUNS:]


def slow(history: list[dict], runs: dict[str, list[dict]]) -> list[tuple[str, float, float]]:
    found = []
    for browser, results in runs.items():
        for result in results:
            name = key(browser, result)
            earlier = [run["loads"][name] for run in history if name in run.get("loads", {})]
            now = result.get("load_seconds", 0)
            if result.get("cached") or len(earlier) < SAMPLES_NEEDED:
                continue
            usual = median(earlier)
            if now > max(usual * SLOW_TIMES, usual + SLOW_EXTRA_SECONDS):
                found.append((name, now, usual))
    return sorted(found)


def flaky(history: list[dict]) -> list[tuple[str, int, int]]:
    counts: dict[str, list[int]] = {}
    for run in history:
        for name, outcome in run["results"].items():
            passed_failed = counts.setdefault(name, [0, 0])
            passed_failed[0] += outcome in PASSES
            passed_failed[1] += outcome in FAILURES
    return sorted((name, p, f) for name, (p, f) in counts.items() if p and f)
