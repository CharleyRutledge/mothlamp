import argparse
import getpass
import itertools
import os
import re
import subprocess
import sys
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import installer
import mascot

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
OUT = ROOT / "report" / "agent"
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

  everything       explore the site, plan every check, run them and test its APIs
  /site <address>  test another website
  /show            show or hide the browser
  /report          open the last report
  /history         time and cost of your runs
  /quit            leave"""


@dataclass
class Session:
    site: str = ""
    show: bool = True
    over: bool = False


def is_address(text: str) -> bool:
    return urlparse(text).scheme in ("http", "https") and " " not in text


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
    elif name == "/history":
        open_history()
    else:
        print(HELP)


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
    return yes or input("  Run them all? [y/N] ").strip().lower() in ("y", "yes")


def everything(
    url: str, show: bool, note: str = "", yes: bool | None = False, pages: int = 0, most: int = 0
) -> int:
    import agent
    import anthropic
    import audit
    from playwright.sync_api import Error, sync_playwright

    claude = client()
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

    if not os.environ.get("ANTHROPIC_API_KEY") and sys.stdin.isatty():
        key = getpass.getpass("? API key (hidden, not saved; Enter to use an ant sign-in) ").strip()
        if key:
            os.environ["ANTHROPIC_API_KEY"] = key
    return anthropic.Anthropic()


def run(items: list[dict], show: bool) -> int:
    import agent
    import anthropic
    import usage
    from playwright.sync_api import Error, sync_playwright

    verdicts = []
    claude = client()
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
                color = {"passed": "green", "failed": "red"}.get(outcome.verdict, "amber")
                print(f"\n  {paint(outcome.verdict.upper(), color)}  {outcome.summary}")
                cost = usage.money(outcome.cost)
                print(paint(f"  {outcome.seconds:.0f}s, about {cost}, {out / 'report.html'}", "dim"))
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


def interactive() -> int:
    banner()
    session, code = Session(), 0
    print(f"\nWhich website? {paint('Type its address, such as https://your-site.com', 'dim')}")
    while True:
        answer = prompt()
        if is_address(answer):
            session.site = answer
            break
        if answer.startswith("/"):
            command(session, answer)
            if session.over:
                return code
        elif answer:
            print(paint("  An address starts with http:// or https://", "red"))
    print(f"\nWhat should I test on {session.site}?")
    while not session.over:
        answer = prompt()
        if answer.startswith("/") or answer in ("quit", "exit"):
            command(session, answer if answer.startswith("/") else "/quit")
        elif is_address(answer):
            command(session, f"/site {answer}")
        elif match := EVERYTHING.match(answer):
            code = everything(session.site, session.show, match.group(3))
        elif answer:
            code = run([{"name": "", "url": session.site, "scenario": answer}], session.show)
            if code != 2:
                print(paint("\n  /report opens the full report. Type another test, or /quit.", "dim"))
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
    if args.command == "uninstall":
        import uninstall

        return uninstall.uninstall(
            ROOT, os.environ.get("MOTHLAMP_LAUNCHER", ""), args.keep_browsers, args.yes
        )
    if VENV_PYTHON.exists() and Path(sys.prefix).resolve() != VENV.resolve():
        return subprocess.call([str(VENV_PYTHON), __file__, *arguments])
    try:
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
            if urlparse(args.url).scheme not in ("http", "https"):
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
