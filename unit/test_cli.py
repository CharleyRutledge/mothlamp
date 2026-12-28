import anthropic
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
    with pytest.raises(SystemExit):
        cli.main(["learned", "shop.test"])


def test_slash_commands_change_the_session(capsys: pytest.CaptureFixture) -> None:
    session = cli.Session()
    cli.command(session, "/site https://shop.test/")
    cli.command(session, "/show")
    cli.command(session, "/quit")
    assert (session.site, session.show, session.over) == ("https://shop.test/", False, True)


def test_the_welcome_box_lines_up() -> None:
    assert len({len(line) for line in cli.boxed(["short", "a longer line"]).splitlines()}) == 1


def test_it_waits_for_your_own_site(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    answers = iter(["", "shop.test", "https://shop.test/", "", "maybe", "n", "/quit"])
    monkeypatch.setattr("builtins.input", lambda question: next(answers))

    assert cli.interactive() == 0
    printed = capsys.readouterr().out
    assert "What should I test on https://shop.test/?" in printed
    assert "bellatrix" not in printed


@pytest.mark.parametrize("text", ["", "shop.test", "http://", "http://[", "ftp://shop.test", "https://a b"])
def test_a_bad_address_does_not_break_it(text: str) -> None:
    assert not cli.is_address(text)


def test_nonsense_at_the_prompt_starts_no_run(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(cli, "run", lambda items, show: pytest.fail(f"ran {items}"))
    session = cli.Session(site="https://shop.test/")

    for answer in ("", "y", "asdfgh", "help", "?", "/nope", "/site http://[", "\x16"):
        assert cli.test(session, answer) is None
    assert not session.over


def test_a_crash_during_a_test_keeps_the_app_open(capsys: pytest.CaptureFixture) -> None:
    def crash() -> int:
        raise RuntimeError("the page went away")

    def stop() -> int:
        raise KeyboardInterrupt

    assert (cli.attempt(crash), cli.attempt(stop)) == (2, 130)
    assert "the page went away" in capsys.readouterr().out


def test_an_empty_or_wrong_key_can_be_typed_again(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    typed = iter(["", "has a space", "wrong-key", "'good-key'"])
    refused = anthropic.AuthenticationError.__new__(anthropic.AuthenticationError)

    class Claude:
        def __init__(self) -> None:
            self.models = self

        def list(self, limit: int) -> None:
            key = cli.os.environ.get("ANTHROPIC_API_KEY")
            if key is None:
                raise TypeError("no sign-in")
            if key != "good-key":
                raise refused

    monkeypatch.setattr(anthropic, "Anthropic", Claude)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(cli.getpass, "getpass", lambda question: next(typed))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "old")
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    assert isinstance(cli.client(), Claude)
    assert cli.os.environ["ANTHROPIC_API_KEY"] == "good-key"
    assert "refused" in capsys.readouterr().out


def test_giving_up_on_the_key_runs_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "client", lambda: None)

    assert cli.run([], False) == 2


def test_again_without_an_earlier_run_says_so(
    monkeypatch: pytest.MonkeyPatch, tmp_path, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(cli, "OUT", tmp_path)
    assert cli.again(False) == 2
    (tmp_path / "replay.json").write_text("not json")
    assert cli.again(False) == 2
    printed = capsys.readouterr().out
    assert "no earlier run" in printed
    assert "damaged" in printed


def test_r_repeats_whichever_ran_last(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr(cli, "OUT", tmp_path)
    one, whole = tmp_path / "replay.json", tmp_path / "everything" / "run.json"
    whole.parent.mkdir()
    one.write_text("{}")
    whole.write_text("[]")
    cli.os.utime(one, (100, 100))

    assert cli.last_run() == whole
    cli.os.utime(whole, (50, 50))
    assert cli.last_run() == one
