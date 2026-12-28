import os
import sys
import threading
from contextlib import contextmanager

FRAME_SECONDS = 0.7
WINGS = ["}i{", ">i<"]
ART = [
    ("           ___", "brass"),
    ("          [___]", "brass"),
    ("          /   \\", "glass"),
    ("         |  ^  |     __ v __", "glass"),
    ("         | (@) |    (__(o)__)", "flame"),
    ("          \\___/", "glass"),
    ("          [===]", "brass"),
    ("         /_____\\", "brass"),
]
COLORS = {"moth": "38;5;230", "flame": "38;5;214", "glass": "38;5;252", "brass": "38;5;178"}


def paint(text: str, color: str) -> str:
    return f"\033[{COLORS[color]}m{text}\033[0m"


def enable_ansi() -> None:
    if os.name == "nt":
        os.system("")


def colored() -> bool:
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"


def animated() -> bool:
    return colored() and not os.environ.get("MOTHLAMP_STILL")


def greet() -> None:
    enable_ansi()
    for line, color in ART:
        print(paint(line, color) if colored() else line)


class Moth:
    def __init__(self, caption: str) -> None:
        self.caption = caption
        self.tick = 0
        self.lock = threading.Lock()

    def line(self) -> str:
        return f"  {paint(WINGS[self.tick % len(WINGS)], 'moth')}  {self.caption}"

    def step(self) -> None:
        with self.lock:
            self.tick += 1
            print(f"\r{self.line()}\033[K", end="", flush=True)

    def say(self, text: str) -> None:
        with self.lock:
            print(f"\r{text}\033[K\n{self.line()}", end="", flush=True)


@contextmanager
def flying(caption: str = "looking for bugs"):
    if not animated():
        yield print
        return
    enable_ansi()
    moth = Moth(caption)
    done = threading.Event()

    def fly() -> None:
        while not done.wait(FRAME_SECONDS):
            moth.step()

    print(f"\033[?25l{moth.line()}", end="", flush=True)
    worker = threading.Thread(target=fly, daemon=True)
    worker.start()
    try:
        yield moth.say
    finally:
        done.set()
        worker.join()
        print("\r\033[K\033[?25h", end="", flush=True)
