import math
import os
import sys
import threading
from contextlib import contextmanager

WIDTH = 40
HEIGHT = 11
CENTER = WIDTH // 2
FRAME_SECONDS = 0.09
ORBIT_FRAMES = 36
OPEN_WINGS = [" __ v __ ", "(__(o)__)"]
CLOSED_WINGS = ["  \\ v /  ", "  (/o\\)  "]
FLAMES = [("  ^  ", " (@) "), ("  '  ", " {@) "), ("  `  ", " (@} "), ("  ^  ", " {@} ")]
LAMP = [
    "  ___  ",
    " [___] ",
    " /   \\ ",
    "|     |",
    "|     |",
    " \\___/ ",
    " [===] ",
    "/_____\\",
]
LAMP_TOP = 2
COLORS = {
    "moth": "38;5;230",
    "trail": "38;5;240",
    "flame": "38;5;214",
    "spark": "38;5;229",
    "glass": "38;5;252",
    "brass": "38;5;178",
}


def moth_position(tick: int) -> tuple[int, int, bool]:
    angle = 2 * math.pi * (tick % ORBIT_FRAMES) / ORBIT_FRAMES
    column = round(CENTER + 14 * math.cos(angle))
    row = round(5 + 3.4 * math.sin(angle) + 0.6 * math.sin(angle * 3))
    return row, column, math.sin(angle) < 0


def draw(canvas: list, row: int, column: int, text: str, color: str, solid: bool = False) -> None:
    for offset, char in enumerate(text):
        x = column + offset
        if 0 <= row < HEIGHT and 0 <= x < WIDTH and (solid or char != " "):
            canvas[row][x] = (char, color)


def draw_moth(canvas: list, tick: int) -> None:
    row, column, _ = moth_position(tick)
    wings = OPEN_WINGS if (tick // 2) % 2 == 0 else CLOSED_WINGS
    for offset, line in enumerate(wings):
        draw(canvas, row - 1 + offset, column - len(line) // 2, line, "moth")


def draw_lamp(canvas: list, tick: int) -> None:
    left = CENTER - 3
    for index, line in enumerate(LAMP):
        start = len(line) - len(line.lstrip())
        color = "glass" if 2 <= index <= 5 else "brass"
        draw(canvas, LAMP_TOP + index, left + start, line.strip(), color, solid=True)
    tip, body = FLAMES[(tick // 2) % len(FLAMES)]
    draw(canvas, LAMP_TOP + 3, left + 1, tip, "spark")
    draw(canvas, LAMP_TOP + 4, left + 1, body, "flame")


def frame(tick: int, color: bool = True) -> list[str]:
    canvas = [[(" ", "")] * WIDTH for _ in range(HEIGHT)]
    for age in (4, 2):
        row, column, _ = moth_position(tick - age)
        draw(canvas, row, column, ".", "trail")
    behind = moth_position(tick)[2]
    if behind:
        draw_moth(canvas, tick)
    draw_lamp(canvas, tick)
    if not behind:
        draw_moth(canvas, tick)
    return [
        "".join(f"\033[{COLORS[name]}m{char}\033[0m" if color and name else char for char, name in row)
        for row in canvas
    ]


def enable_ansi() -> None:
    if os.name == "nt":
        os.system("")


def animated() -> bool:
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"


def enter_pressed(wait: float) -> bool:
    if os.name == "nt":
        import msvcrt
        import time

        time.sleep(wait)
        return msvcrt.kbhit() and msvcrt.getwch() == "\r"
    import select

    if select.select([sys.stdin], [], [], wait)[0]:
        sys.stdin.readline()
        return True
    return False


class Moth:
    def __init__(self, caption: str) -> None:
        self.caption = caption
        self.tick = 0
        self.drawn = 0
        self.lock = threading.Lock()

    def show(self) -> None:
        lines = [*frame(self.tick), self.caption.center(WIDTH)]
        print("".join(f"\033[2K{line}\n" for line in lines), end="", flush=True)
        self.drawn = len(lines)
        self.tick += 1

    def clear(self) -> None:
        if self.drawn:
            print(f"\033[{self.drawn}F\033[J", end="", flush=True)
            self.drawn = 0

    def step(self) -> None:
        with self.lock:
            self.clear()
            self.show()

    def say(self, line: str) -> None:
        with self.lock:
            self.clear()
            print(line)
            self.show()


def greet(caption: str = "press Enter to begin", seconds: float = 30) -> None:
    enable_ansi()
    if not animated() or not sys.stdin.isatty():
        print("\n".join(frame(4, color=False)))
        return
    moth = Moth(caption)
    print("\033[?25l", end="")
    try:
        for _ in range(int(seconds / FRAME_SECONDS)):
            moth.step()
            if enter_pressed(FRAME_SECONDS):
                break
    finally:
        print("\033[?25h", end="", flush=True)


@contextmanager
def flying(caption: str = "looking for bugs"):
    if not animated():
        yield print
        return
    moth = Moth(caption)
    done = threading.Event()

    def fly() -> None:
        while not done.wait(FRAME_SECONDS):
            moth.step()

    print("\033[?25l", end="")
    moth.step()
    worker = threading.Thread(target=fly, daemon=True)
    worker.start()
    try:
        yield moth.say
    finally:
        done.set()
        worker.join()
        moth.clear()
        print("\033[?25h", end="", flush=True)
