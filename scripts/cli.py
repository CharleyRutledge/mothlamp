import argparse
import getpass
import itertools
import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

import mascot

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
OUT = ROOT / "report" / "agent"
DEFAULT_SITE = "https://demos.bellatrix.solutions/"
COMMAND = os.environ.get("MOTHLAMP_COMMAND", "./mothlamp")
COLORS = {"amber": "38;5;214", "green": "38;5;78", "red": "38;5;203", "dim": "2", "bold": "1"}


def paint(text: str, color: str) -> str:
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{COLORS[color]}m{text}\033[0m"


def banner() -> None:
    mascot.greet()
    print(paint("\n          m o t h l a m p", "bold"))
    print(paint("    draws your bugs into the light\n", "dim"))


def step_line(number: int, action: str, ok: bool) -> str:
    mark = paint("ok  ", "green") if ok else paint("fail", "red")
    return f"  {number:>2}  {mark}  {action}"


def ask(question: str, default: str = "") -> str:
    hint = paint(f" [{default}]", "dim") if default else ""
    return input(f"{paint('?', 'amber')} {question}{hint} ").strip() or default


def setup() -> int:
    steps = [
        [sys.executable, "-m", "venv", str(VENV)],
        [str(VENV_PYTHON), "-m", "pip", "install", "--quiet", "--require-hashes", "-r", "requirements.txt"],
        [str(VENV_PYTHON), "-m", "playwright", "install", "chromium"],
    ]
    for label, command in zip(
        ["Creating .venv", "Installing packages", "Installing the browser"], steps, strict=True
    ):
        print(paint(label, "amber"))
        if subprocess.call(command, cwd=ROOT):
            print(paint(f"{label} failed.", "red"), file=sys.stderr)
            return 1
    print(paint(f"Ready. Start with: {COMMAND}", "green"))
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
                color = "green" if outcome.verdict == "passed" else "red"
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
    site, code = DEFAULT_SITE, 0
    scenario = "Add Falcon 9 to the cart and check the total includes VAT"
    while True:
        site = ask("Which website?", site)
        if urlparse(site).scheme not in ("http", "https"):
            print(paint("The address must start with http:// or https://", "red"))
            site = DEFAULT_SITE
            continue
        scenario = ask("What should be tested?", scenario)
        show = ask("Watch the browser? y/n", "y").lower().startswith("y")
        code = run([{"name": "", "url": site, "scenario": scenario}], show)
        if code != 2 and ask("Open the report? y/n", "y").lower().startswith("y"):
            webbrowser.open((OUT / "report.html").as_uri())
        if not ask("Test something else? y/n", "n").lower().startswith("y"):
            return code


def open_history() -> int:
    import usage

    records = usage.load(OUT / "history.jsonl")
    for line in usage.totals(records):
        print(line)
    for record in records[-10:]:
        verdict = paint(f"{record['verdict']:<10}", "green" if record["verdict"] == "passed" else "red")
        print(f"  {record['when']}  {verdict} {usage.money(record['cost'])}  {record['scenario'][:60]}")
    return 0


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="mothlamp", description="Test a website in plain English.")
    commands = top.add_subparsers(dest="command")
    commands.add_parser("setup", help="install everything into .venv")
    one = commands.add_parser("run", help="test one scenario")
    one.add_argument("url")
    one.add_argument("scenario")
    saved = commands.add_parser("scenarios", help="run every scenario in scenarios.json")
    for command in (one, saved):
        command.add_argument("--show", action="store_true", help="watch the browser")
    commands.add_parser("history", help="time and cost of the runs on this computer")
    commands.add_parser("tests", help="run the browser tests; extra options go to pytest")
    remove = commands.add_parser("uninstall", help="remove the installed copy")
    remove.add_argument("--yes", action="store_true", help="do not ask first")
    remove.add_argument("--browsers", action="store_true", help="also delete the Playwright browsers")
    return top


def main(arguments: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if arguments is None else arguments
    top = parser()
    args, rest = top.parse_known_args(arguments)
    if rest and args.command != "tests":
        top.error(f"unrecognized arguments: {' '.join(rest)}")
    if args.command == "setup":
        return setup()
    if args.command == "uninstall":
        import uninstall

        return uninstall.uninstall(ROOT, os.environ.get("MOTHLAMP_LAUNCHER", ""), args.browsers, args.yes)
    if VENV_PYTHON.exists() and Path(sys.prefix).resolve() != VENV.resolve():
        return subprocess.call([str(VENV_PYTHON), __file__, *arguments])
    try:
        if args.command == "tests":
            return subprocess.call([sys.executable, "-m", "pytest", *rest], cwd=ROOT)
        if args.command == "history":
            return open_history()
        if args.command == "scenarios":
            import agent

            return run(agent.load_scenarios(ROOT / "scenarios.json"), args.show)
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
