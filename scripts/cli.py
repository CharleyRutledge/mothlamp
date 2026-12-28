import argparse
import getpass
import itertools
import json
import os
import re
import subprocess
import sys
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import installer
import lessons
import mascot
import update

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
OUT = ROOT / "report" / "agent"
YES, NO, LEAVE = ("y", "yes"), ("n", "no"), ("/quit", "/exit", "quit", "exit")
COMMAND = os.environ.get("MOTHLAMP_COMMAND", "./mothlamp")
EVERYTHING = re.compile(r"^(/all|(test )?everything)\b[ ,:.-]*(.*)$", re.I)
COLORS = {"amber": "38;5;214", "green": "38;5;78", "red": "38;5;203", "dim": "2", "bold": "1"}


def paint(text: str, color: str) -> str:
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{COLORS[color]}m{text}\033[0m"


def boxed(lines: list[str]) -> str:
    try:
        "\u256d\u256e\u2570\u256f\u2502\u2500".encode(sys.stdout.encoding or "ascii")
        corners, side, flat = "\u256d\u256e\u2570\u256f", "\u2502", "\u2500"
    except (UnicodeEncodeError, LookupError):
        corners, side, flat = "++++", "|", "-"
    width = max(len(line) for line in lines) + 2
    body = [f"{side} {line.ljust(width - 1)}{side}" for line in lines]
    return "\n".join([corners[0] + flat * width + corners[1], *body, corners[2] + flat * width + corners[3]])


def banner() -> None:
    mascot.greet()
    print()
    print(
        boxed(
            ["Mothlamp  draws your bugs into the light", "Say what to test in plain English. /help for more."]
        )
    )


def step_line(number: int, action: str, ok: bool) -> str:
    mark = paint("ok  ", "green") if ok else paint("fail", "red")
    return f"  {number:>2}  {mark}  {action}"


HELP = """  Type what to test, such as: log in and check that the dashboard is shown

  r                run the last test, or all the checks, again without Claude
  everything       explore the site, plan every check, run them and test its APIs
  /site <address>  test another website
  /show            show or hide the browser
  /report          open the last report
  /learned         what it remembers about this site
  /forget          forget what it remembers about this site
  /history         time and cost of your runs
  /quit            leave"""


@dataclass
class Session:
    site: str = ""
    show: bool = True
    over: bool = False


def is_address(text: str) -> bool:
    try:
        parts = urlparse(text)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc) and " " not in text


def ask_yes_no(question: str) -> bool | None:
    while True:
        answer = input(question).strip().lower()
        if answer in YES or answer in NO:
            return answer in YES
        if answer in LEAVE:
            return None
        print(paint("  Type y or n.", "red"))


def command(session: Session, text: str) -> None:
    name, _, value = text.partition(" ")
    value = value.strip()
    if name in ("/quit", "/exit"):
        session.over = True
    elif name == "/site" and is_address(value):
        session.site = value
        print(paint(f"  Testing {value}", "dim"))
    elif name == "/site":
        print(paint("  Use /site followed by an address that starts with http:// or https://", "red"))
    elif name == "/show":
        session.show = not session.show
        print(paint(f"  The browser is {'shown' if session.show else 'hidden'}.", "dim"))
    elif name == "/report" and (report := last_report()):
        webbrowser.open(report.as_uri())
    elif name == "/report":
        print(paint("  There is no report yet.", "dim"))
    elif name == "/learned":
        learned(session.site)
    elif name == "/forget":
        forget(session.site)
    elif name == "/history":
        open_history()
    else:
        print(HELP)


def learned(url: str) -> int:
    notes = lessons.load(lessons.path_for(OUT / "history.jsonl"), url)
    for note in notes:
        print(f"  - {note}")
    if not notes:
        print(paint("  Nothing is remembered about this site yet.", "dim"))
    return 0


def forget(url: str) -> int:
    gone = lessons.forget(lessons.path_for(OUT / "history.jsonl"), url)
    print(paint("  Forgotten." if gone else "  There was nothing to forget.", "dim"))
    return 0


def last_report() -> Path | None:
    reports = list(OUT.rglob("report.html")) if OUT.is_dir() else []
    return max(reports, key=lambda path: path.stat().st_mtime, default=None)


def approve(checks: list[dict], cost: float, yes: bool | None = False) -> bool:
    print()
    for number, check in enumerate(checks, 1):
        print(f"  {number:>3}. {check['name']}")
    print(f"\n  {len(checks)} checks, about ${cost:.2f}.")
    if yes is None:
        return False
    return yes or bool(ask_yes_no("  Run them all? [y/n] "))


def everything(
    url: str, show: bool, note: str = "", yes: bool | None = False, pages: int = 0, most: int = 0
) -> int:
    import agent
    import anthropic
    import audit
    from playwright.sync_api import Error, sync_playwright

    claude = client()
    if claude is None:
        return 2
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**agent.launch_options(), headless=not show)
        try:
            return audit.run(
                browser,
                claude,
                url,
                OUT / "everything",
                OUT / "history.jsonl",
                note,
                lambda checks, cost: approve(checks, cost, yes),
                print,
                pages or audit.MAX_PAGES,
                most,
            )
        except (anthropic.AnthropicError, TypeError) as error:
            print(paint(f"\nCould not call Claude. Check your API key. {error}", "red"), file=sys.stderr)
            return 2
        except Error as error:
            print(paint(f"\nThe browser could not do that: {error.message}", "red"), file=sys.stderr)
            return 2
        finally:
            browser.close()


def prompt() -> str:
    return input(f"\n{paint('>', 'amber')} ").strip()


def setup() -> int:
    python = str(VENV_PYTHON)
    pip = [
        python,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--no-cache-dir",
        "--require-hashes",
        "-r",
        "requirements.txt",
    ]
    steps = [
        ("Preparing", 5, [sys.executable, "-m", "venv", str(VENV)]),
        ("Installing packages", 35, pip),
        ("Downloading the browser", 60, [python, "-m", "playwright", "install", "chromium"]),
    ]
    if installer.install(steps, ROOT, ROOT / "setup.log"):
        return 1
    print(paint("Mothlamp is ready.", "green"))
    if COMMAND != "mothlamp":
        print(f"Start with: {COMMAND}")
    return 0


def client():
    import anthropic

    if not sys.stdin.isatty():
        return anthropic.Anthropic()
    while True:
        try:
            claude = anthropic.Anthropic()
            claude.models.list(limit=1)
            return claude
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            print(paint("  Claude refused that API key.", "red"))
        except anthropic.APIConnectionError:
            print(paint("  Could not reach Claude. Check your connection and try again.", "red"))
            return None
        except anthropic.APIError:
            return claude
        except (anthropic.AnthropicError, TypeError):
            pass
        os.environ.pop("ANTHROPIC_API_KEY", None)
        key = ask_key()
        if key is None:
            return None
        os.environ["ANTHROPIC_API_KEY"] = key


def ask_key() -> str | None:
    while True:
        key = getpass.getpass("? API key (hidden, not saved; right-click pastes; /quit to stop) ")
        key = key.strip().strip("'\"")
        if key in LEAVE:
            return None
        if key and key.isascii() and key.isprintable() and " " not in key:
            return key
        print(paint("  That is not a key. Paste the whole key, then press Enter.", "red"))


def show_outcome(outcome, out: Path) -> None:
    import usage

    color = {"passed": "green", "failed": "red"}.get(outcome.verdict, "amber")
    print(f"\n  {paint(outcome.verdict.upper(), color)}  {outcome.summary}")
    cost = usage.money(outcome.cost)
    print(paint(f"  {outcome.seconds:.0f}s, about {cost}, {out / 'report.html'}", "dim"))


def last_run() -> Path | None:
    saved = [OUT / "replay.json", OUT / "everything" / "run.json"]
    return max((path for path in saved if path.exists()), key=lambda path: path.stat().st_mtime, default=None)


def have_passwords(target: Path, saved: dict | list) -> bool:
    import vault

    text = json.dumps(saved)
    if target.name == "run.json":
        runs = [target.parent / item["folder"] / "replay.json" for item in saved]
        text = "".join(run.read_text(encoding="utf-8") for run in runs if run.exists())
    for number in vault.missing(text):
        if not sys.stdin.isatty():
            print(
                f"Passwords are not saved. Set {vault.variable(number)} and run this again.", file=sys.stderr
            )
            return False
        value = getpass.getpass(f"? {vault.name(number)} used in this test (hidden, not saved; Enter stops) ")
        if not value:
            return False
        vault.supply(number, value)
    return True


def again(show: bool) -> int:
    import agent
    from playwright.sync_api import Error, sync_playwright

    target = last_run()
    if target is None:
        print(paint("  There is no earlier run yet.", "dim"))
        return 2
    try:
        saved = json.loads(target.read_text(encoding="utf-8"))
        if not have_passwords(target, saved):
            return 2
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(**agent.launch_options(), headless=not show)
            try:
                return again_all(browser) if target.name == "run.json" else again_one(browser, saved)
            finally:
                browser.close()
    except (OSError, ValueError, KeyError, TypeError):
        print(paint("  The saved run is damaged. Type the test again.", "red"))
        return 2
    except Error as error:
        print(paint(f"\nThe browser could not do that: {error.message}", "red"), file=sys.stderr)
        return 2


def again_one(browser, saved: dict) -> int:
    import agent

    print(f"\n{paint(saved['scenario'], 'bold')}\n{paint(saved['url'], 'dim')}\n")
    numbers = itertools.count(1)
    outcome = agent.replay(
        browser, saved, OUT, lambda step: print(step_line(next(numbers), step.action, step.ok))
    )
    show_outcome(outcome, OUT)
    return 0 if outcome.verdict == "passed" else 1


def again_all(browser) -> int:
    import audit

    checks = audit.replay(browser, OUT / "everything", print)
    print(f"\n  {audit.tally(checks)}")
    print(paint(f"  {OUT / 'everything' / 'replay' / 'report.html'}", "dim"))
    return 0 if all(check["verdict"] == "passed" for check in checks) else 1


def run(items: list[dict], show: bool) -> int:
    import agent
    import anthropic
    from playwright.sync_api import Error, sync_playwright

    verdicts = []
    claude = client()
    if claude is None:
        return 2
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**agent.launch_options(), headless=not show)
        try:
            for item in items:
                print(f"\n{paint(item['scenario'], 'bold')}\n{paint(item['url'], 'dim')}\n")
                out = OUT / agent.folder_name(item["name"])
                numbers = itertools.count(1)

                with mascot.flying() as say:

                    def show_step(step, say=say, numbers=numbers) -> None:
                        say(step_line(next(numbers), step.action, step.ok))

                    outcome = agent.run_one(browser, claude, item, out, OUT / "history.jsonl", show_step)
                show_outcome(outcome, out)
                verdicts.append(outcome.verdict)
        except (anthropic.AnthropicError, TypeError) as error:
            print(paint(f"\nCould not call Claude. Check your API key. {error}", "red"), file=sys.stderr)
            return 2
        except Error as error:
            print(paint(f"\nThe browser could not do that: {error.message}", "red"), file=sys.stderr)
            return 2
        finally:
            browser.close()
    return 0 if all(verdict == "passed" for verdict in verdicts) else 1


def attempt(action) -> int:
    try:
        return action()
    except KeyboardInterrupt:
        print(paint("\n  Stopped. Type another test, or /quit.", "dim"))
        return 130
    except EOFError:
        raise
    except Exception as error:
        print(paint(f"\n  That did not work: {type(error).__name__}: {str(error)[:300]}", "red"))
        return 2


def ask_site(session: Session) -> bool:
    print(f"\nWhich website? {paint('Type its address, such as https://your-site.com', 'dim')}")
    while not session.over:
        answer = prompt()
        if is_address(answer):
            session.site = answer
            return True
        if answer.startswith("/") or answer in LEAVE:
            command(session, answer if answer.startswith("/") else "/quit")
        elif answer:
            print(paint("  An address starts with http:// or https://", "red"))
    return False


def test(session: Session, answer: str) -> int | None:
    if answer in ("r", "again", "/again"):
        return attempt(lambda: again(session.show))
    if answer.startswith("/") or answer in LEAVE:
        command(session, answer if answer.startswith("/") else "/quit")
    elif is_address(answer):
        command(session, f"/site {answer}")
    elif answer.lower() in ("help", "?"):
        print(HELP)
    elif match := EVERYTHING.match(answer):
        return attempt(lambda: everything(session.site, session.show, match.group(3)))
    elif len(answer.split()) == 1:
        print(paint("  Describe what to test in a few words, or type /help.", "red"))
    elif answer:
        item = {"name": "", "url": session.site, "scenario": answer}
        return attempt(lambda: run([item], session.show))
    return None


def interactive() -> int:
    banner()
    if sys.stdin.isatty() and update.available(ROOT):
        print(paint(update.NOTICE.format(command=COMMAND), "amber"))
    session, code = Session(), 0
    if not ask_site(session):
        return code
    show = ask_yes_no("\nDo you want to watch the browser? [y/n] ")
    if show is None:
        return code
    session.show = show
    print(f"\nWhat should I test on {session.site}?")
    while not session.over:
        result = test(session, prompt())
        if result is None:
            continue
        code = result
        if code in (0, 1):
            print(paint("\n  Type another test, r to run that one again for free, /report or /quit.", "dim"))
    return code


def open_history() -> int:
    import usage

    records = usage.load(OUT / "history.jsonl")
    for line in usage.totals(records):
        print(line)
    for record in records[-10:]:
        color = {"passed": "green", "failed": "red"}.get(record["verdict"], "amber")
        verdict = paint(f"{record['verdict']:<15}", color)
        print(f"  {record['when']}  {verdict} {usage.money(record['cost'])}  {record['scenario'][:60]}")
    return 0


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="mothlamp", description="Test a website in plain English.")
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    top.add_argument("--version", action="version", version=f"mothlamp {version}")
    commands = top.add_subparsers(dest="command")
    commands.add_parser("setup", help="install everything into .venv")
    one = commands.add_parser("run", help="test one scenario")
    one.add_argument("url")
    one.add_argument("scenario")
    whole = commands.add_parser("all", help="explore a site, test every feature and its APIs")
    whole.add_argument("url")
    whole.add_argument("--note", default="", help="what it needs, such as a test login")
    whole.add_argument("--yes", action="store_true", help="run the plan without asking")
    whole.add_argument("--plan", action="store_true", help="explore and plan only, then stop")
    whole.add_argument("--pages", type=int, default=0, help="most pages to explore (default 40)")
    whole.add_argument("--show", action="store_true", help="watch the browser")
    whole.add_argument("--checks", type=int, default=0, help="run only this many, most important first")
    saved = commands.add_parser("scenarios", help="run every scenario in scenarios.json")
    for command in (one, saved, whole):
        command.add_argument("--model", help="the Claude model that runs the checks")
    for command in (one, saved):
        command.add_argument("--show", action="store_true", help="watch the browser")
    replay = commands.add_parser("again", help="run the last test or checks again from saved steps")
    replay.add_argument("--show", action="store_true", help="watch the browser")
    commands.add_parser("update", help="get the newest version")
    for name, text in (("learned", "show"), ("forget", "erase")):
        memory = commands.add_parser(name, help=f"{text} what it remembers about a site")
        memory.add_argument("url")
    commands.add_parser("history", help="time and cost of the runs on this computer")
    remove = commands.add_parser("uninstall", help="remove Mothlamp and everything it downloaded")
    remove.add_argument("--yes", action="store_true", help="do not ask first")
    remove.add_argument("--keep-browsers", action="store_true", help="leave the downloaded browsers")
    return top


def main(arguments: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if arguments is None else arguments
    top = parser()
    args = top.parse_args(arguments)
    if getattr(args, "model", None):
        os.environ["MOTHLAMP_MODEL"] = args.model
    if args.command == "setup":
        return setup()
    if args.command == "update":
        return update.update(ROOT)
    if args.command == "uninstall":
        import uninstall

        return uninstall.uninstall(
            ROOT, os.environ.get("MOTHLAMP_LAUNCHER", ""), args.keep_browsers, args.yes
        )
    if VENV_PYTHON.exists() and Path(sys.prefix).resolve() != VENV.resolve():
        return subprocess.call([str(VENV_PYTHON), __file__, *arguments])
    try:
        if args.command == "again":
            return again(args.show)
        if args.command in ("learned", "forget"):
            if not is_address(args.url):
                top.error("the address must start with http:// or https://")
            return learned(args.url) if args.command == "learned" else forget(args.url)
        if args.command == "history":
            return open_history()
        if args.command == "scenarios":
            import agent

            return run(agent.load_scenarios(ROOT / "scenarios.json"), args.show)
        if args.command == "all":
            if not is_address(args.url):
                top.error("the address must start with http:// or https://")
            return everything(
                args.url, args.show, args.note, None if args.plan else args.yes, args.pages, args.checks
            )
        if args.command == "run":
            if not is_address(args.url):
                top.error("the address must start with http:// or https://")
            return run([{"name": "", "url": args.url, "scenario": args.scenario}], args.show)
        return interactive()
    except ModuleNotFoundError as error:
        print(f"{error.name} is not installed. Run: {COMMAND} setup", file=sys.stderr)
        return 2
    except (KeyboardInterrupt, EOFError):
        print()
        return 130


if __name__ == "__main__":
    sys.exit(main())
