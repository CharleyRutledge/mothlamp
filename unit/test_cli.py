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


def test_slash_commands_change_the_session(capsys: pytest.CaptureFixture) -> None:
    session = cli.Session()
    cli.command(session, "/site https://shop.test/")
    cli.command(session, "/show")
    cli.command(session, "/quit")
    assert (session.site, session.show, session.over) == ("https://shop.test/", False, True)


def test_the_welcome_box_lines_up() -> None:
    assert len({len(line) for line in cli.boxed(["short", "a longer line"]).splitlines()}) == 1


def test_it_waits_for_your_own_site(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    answers = iter(["", "shop.test", "https://shop.test/", "/quit"])
    monkeypatch.setattr("builtins.input", lambda question: next(answers))

    assert cli.interactive() == 0
    printed = capsys.readouterr().out
    assert "What should I test on https://shop.test/?" in printed
    assert "bellatrix" not in printed
