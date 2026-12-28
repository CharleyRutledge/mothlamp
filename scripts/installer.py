import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import mascot

WIDTH = 30
REFRESH_SECONDS = 0.5
PERCENT = re.compile(r"(\d{1,3})%")


def fraction(text: str) -> float:
    found = PERCENT.findall(text)
    return min(int(found[-1]), 100) / 100 if found else 0.0


def glyphs() -> tuple[str, str]:
    try:
        "\u2501\u2500".encode(sys.stdout.encoding or "ascii")
    except (UnicodeEncodeError, LookupError):
        return "#", "-"
    return "\u2501", "\u2500"


def bar(done: float) -> str:
    full, empty = glyphs()
    filled = round(WIDTH * min(max(done, 0.0), 1.0))
    return mascot.paint(full * filled, "flame") + empty * (WIDTH - filled)


def run_step(command: list[str], folder: Path, log: Path, report) -> int:
    reached = [0.0]
    with log.open("ab") as record:
        process = subprocess.Popen(command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        def follow() -> None:
            while chunk := process.stdout.read1(4096):
                record.write(chunk)
                reached[0] = max(reached[0], fraction(chunk.decode(errors="replace")))

        reader = threading.Thread(target=follow, daemon=True)
        reader.start()
        while reader.is_alive():
            report(reached[0])
            reader.join(REFRESH_SECONDS)
        return process.wait()


def install(steps: list[tuple[str, int, list[str]]], folder: Path, log: Path) -> int:
    live = mascot.colored()
    mascot.enable_ansi()
    log.write_bytes(b"")
    total = sum(weight for _, weight, _ in steps)
    finished = 0
    started = time.monotonic()
    for label, weight, command in steps:

        def report(part: float, label: str = label, weight: int = weight, before: int = finished) -> None:
            if live:
                done = (before + weight * part) / total
                seconds = time.monotonic() - started
                print(f"\r  {bar(done)} {done:4.0%}  {label} ({seconds:.0f}s)\033[K", end="", flush=True)

        if not live:
            print(label, flush=True)
        if run_step(command, folder, log, report):
            lines = log.read_text(errors="replace").splitlines()[-15:]
            print(f"\n{label} failed. The last lines were:", file=sys.stderr)
            print("\n".join(lines), file=sys.stderr)
            print(f"Full log: {log}", file=sys.stderr)
            return 1
        finished += weight
    if live:
        print(f"\r  {bar(1)} 100%  Done in {time.monotonic() - started:.0f}s\033[K")
    return 0
