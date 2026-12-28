from pathlib import Path

import pytest
import uninstall


def installed(tmp_path: Path) -> tuple[Path, Path]:
    app = tmp_path / "app"
    (app / "scripts").mkdir(parents=True)
    (app / "scripts" / "cli.py").write_text("")
    locked = app / "locked"
    locked.write_text("")
    locked.chmod(0o400)
    launcher = tmp_path / "bin" / "mothlamp"
    launcher.parent.mkdir()
    launcher.write_text(f'#!/bin/sh\nexec python3 "{app}/scripts/cli.py" "$@"\n')
    return app, launcher


def test_an_installed_copy_is_removed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    app, launcher = installed(tmp_path)

    assert uninstall.uninstall(app, str(launcher), browsers=False, confirmed=True) == 0
    assert not app.exists()
    assert not launcher.exists()


def test_saying_no_keeps_everything(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builtins.input", lambda question: "")
    app, launcher = installed(tmp_path)

    assert uninstall.uninstall(app, str(launcher), browsers=False, confirmed=False) == 1
    assert app.exists()
    assert launcher.exists()


def test_a_downloaded_copy_is_never_deleted(tmp_path: Path) -> None:
    _, launcher = installed(tmp_path)
    clone = tmp_path / "clone"
    (clone / "scripts").mkdir(parents=True)
    (clone / "scripts" / "cli.py").write_text("")

    assert uninstall.uninstall(clone, "", browsers=False, confirmed=True) == 2
    assert uninstall.uninstall(clone, str(launcher), browsers=False, confirmed=True) == 2
    assert clone.exists()
