import subprocess
from pathlib import Path

import pytest
import update


def commit(repository: Path, name: str, text: str) -> None:
    target = repository / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(repository), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repository), *identity, "commit", "-qm", name], check=True)


@pytest.fixture
def copies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    monkeypatch.delenv("MOTHLAMP_NO_UPDATE_CHECK", raising=False)
    published, installed = tmp_path / "published", tmp_path / "installed"
    subprocess.run(["git", "init", "-q", str(published)], check=True)
    commit(published, "scripts/cli.py", "from pathlib import Path\nPath(__file__).with_name('ran').touch()\n")
    subprocess.run(["git", "clone", "-q", str(published), str(installed)], check=True)
    return published, installed


def test_a_new_version_is_noticed_and_installed(copies: tuple[Path, Path], capsys) -> None:
    published, installed = copies
    assert not update.available(installed, 0)
    assert update.update(installed) == 0
    assert "already up to date" in capsys.readouterr().out

    commit(published, "new.txt", "new")

    assert update.available(installed, 0)
    assert update.update(installed) == 0
    assert (installed / "new.txt").exists()
    assert (installed / "scripts" / "ran").exists()
    assert not update.available(installed, 0)


def test_an_update_that_did_not_finish_is_tried_again(copies: tuple[Path, Path], capsys) -> None:
    published, installed = copies
    working = (published / "scripts" / "cli.py").read_text()
    commit(published, "scripts/cli.py", "raise SystemExit(1)\n")

    assert update.update(installed) == 1
    assert update.update(installed) == 1
    assert "already up to date" not in capsys.readouterr().out

    commit(published, "scripts/cli.py", working)
    assert update.update(installed) == 0
    assert update.update(installed) == 0
    assert "already up to date" in capsys.readouterr().out


def test_only_a_release_is_offered_once_there_is_one(copies: tuple[Path, Path]) -> None:
    published, installed = copies
    subprocess.run(["git", "-C", str(published), "tag", "v1.9.0"], check=True)
    commit(published, "later.txt", "not released")
    assert not update.available(installed, 0)

    commit(published, "released.txt", "released")
    subprocess.run(["git", "-C", str(published), "tag", "v1.10.0"], check=True)
    commit(published, "unreleased.txt", "not released")
    assert update.available(installed, 0)
    assert update.update(installed) == 0

    assert (installed / "released.txt").exists()
    assert not (installed / "unreleased.txt").exists()
    assert not update.available(installed, 0)


def test_a_folder_that_cannot_update_says_why(tmp_path: Path, capsys) -> None:
    assert not update.available(tmp_path, 0)
    assert update.update(tmp_path) == 1
    assert "Could not update" in capsys.readouterr().err


def test_the_check_can_be_switched_off(copies: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    published, installed = copies
    commit(published, "new.txt", "new")
    monkeypatch.setenv("MOTHLAMP_NO_UPDATE_CHECK", "1")

    assert not update.available(installed, 0)
