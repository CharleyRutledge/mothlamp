import mascot
import pytest


def test_the_welcome_picture_is_printed_once_and_holds_still(capsys: pytest.CaptureFixture) -> None:
    mascot.greet()
    printed = capsys.readouterr().out
    assert "[===]" in printed
    assert "(o)" in printed
    assert "\033" not in printed


def test_the_working_moth_is_one_slow_line() -> None:
    assert mascot.FRAME_SECONDS >= 0.5
    moth = mascot.Moth("looking")
    assert "\n" not in moth.line()


def test_the_moth_can_be_kept_still(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    monkeypatch.setenv("MOTHLAMP_STILL", "1")
    assert not mascot.animated()
