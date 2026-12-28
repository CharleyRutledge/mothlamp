from pathlib import Path

import history
import visual
from PIL import Image


def run(outcome: str, cached: bool = False) -> dict:
    return {"Chromium": [{"test": "t", "screen": "phone", "outcome": outcome, "cached": cached}]}


def test_a_test_that_passes_and_fails_is_flaky() -> None:
    runs = history.add_run([], run("passed"), "one")
    assert history.flaky(runs) == []
    runs = history.add_run(runs, run("failed"), "two")
    assert history.flaky(runs) == [("Chromium | phone | t", 1, 1)]


def test_cached_results_are_not_counted_again() -> None:
    assert history.add_run([], run("passed", cached=True), "one") == []


def test_history_keeps_a_limited_number_of_runs() -> None:
    runs: list[dict] = []
    for number in range(history.KEPT_RUNS + 5):
        runs = history.add_run(runs, run("passed"), str(number))
    assert len(runs) == history.KEPT_RUNS


def timed(seconds: float) -> dict:
    return {"Chromium": [{"test": "t", "screen": "phone", "outcome": "passed", "load_seconds": seconds}]}


def test_a_much_slower_page_is_reported_once_there_is_enough_history() -> None:
    runs: list[dict] = []
    for number in range(history.SAMPLES_NEEDED):
        assert history.slow(runs, timed(9.0)) == []
        runs = history.add_run(runs, timed(1.0), str(number))
    assert history.slow(runs, timed(2.5)) == []
    assert history.slow(runs, timed(4.0)) == [("Chromium | phone | t", 4.0, 1.0)]


def picture(path: Path, colour: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (40, 40), colour).save(path, quality=90)


def test_comparison_reports_changed_and_new_screenshots(tmp_path: Path) -> None:
    for name, colour in (("same", "white"), ("moved", "black"), ("added", "white")):
        picture(tmp_path / "shots" / "phone" / f"{name}.jpg", colour)
    for name in ("same", "moved"):
        picture(tmp_path / "baseline" / "phone" / f"{name}.jpg", "white")

    changed, new = visual.compare(tmp_path / "shots", tmp_path / "baseline", tmp_path / "diffs")

    assert [name for name, _ in changed] == ["phone/moved.jpg"]
    assert new == ["phone/added.jpg"]
    assert (tmp_path / "diffs" / "phone" / "moved.jpg").exists()
