import cli
import pytest


def test_every_command_is_understood() -> None:
    args = cli.parser().parse_args(["run", "https://shop.test/", "Look", "--show"])
    assert (args.command, args.url, args.scenario, args.show) == ("run", "https://shop.test/", "Look", True)


def test_a_step_is_shown_in_plain_text_when_not_a_terminal() -> None:
    assert cli.step_line(1, "click: button, Send", True) == "   1  ok    click: button, Send"
    assert "fail" in cli.step_line(2, "check_text: Thanks", False)


def test_a_bad_address_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr(cli, "VENV_PYTHON", tmp_path / "python")
    with pytest.raises(SystemExit):
        cli.main(["run", "shop.test", "Look"])
