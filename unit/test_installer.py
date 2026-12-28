import sys
from pathlib import Path

import installer
import pytest


def test_the_latest_percentage_is_read_from_download_output() -> None:
    assert installer.fraction("|   | 10% of 316 MiB\n|   | 40% of 316 MiB") == 0.4
    assert installer.fraction("Collecting anthropic") == 0


def test_only_the_progress_is_shown_when_every_step_works(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    steps = [("Installing packages", 1, [sys.executable, "-c", "print('noisy details')"])]

    assert installer.install(steps, tmp_path, tmp_path / "setup.log") == 0
    assert capsys.readouterr().out == "Installing packages\n"
    assert "noisy details" in (tmp_path / "setup.log").read_text()


def test_a_failed_step_shows_why(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    steps = [("Installing packages", 1, [sys.executable, "-c", "raise SystemExit('no network')"])]

    assert installer.install(steps, tmp_path, tmp_path / "setup.log") == 1
    assert "no network" in capsys.readouterr().err
