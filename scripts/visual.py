import base64
import re
import shutil
from pathlib import Path

from PIL import Image, ImageChops

PIXEL_TOLERANCE = 40
CHANGED_SHARE = 0.005


def shot_name(result: dict) -> str:
    test = result["test"].partition("::")[2]
    slug = re.sub(r"[^A-Za-z0-9]+", "-", test).strip("-").lower()
    return f"{result.get('screen', 'unknown')}/{slug}.jpg"


def save(results: list[dict], folder: Path) -> dict[str, dict]:
    saved = {}
    for result in results:
        if not result.get("screenshot"):
            continue
        name = shot_name(result)
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(base64.b64decode(result["screenshot"]))
        saved[name] = result
    return saved


def _padded(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    canvas = Image.new("RGB", size, "white")
    canvas.paste(image, (0, 0))
    return canvas


def difference(before: Path, after: Path, target: Path) -> float:
    with Image.open(before) as old, Image.open(after) as new:
        size = (max(old.width, new.width), max(old.height, new.height))
        first, second = _padded(old.convert("RGB"), size), _padded(new.convert("RGB"), size)
    mask = ImageChops.difference(first, second).convert("L").point(lambda v: 255 * (v > PIXEL_TOLERANCE))
    share = mask.histogram()[255] / (size[0] * size[1])
    if share >= CHANGED_SHARE:
        faded = Image.blend(second, Image.new("RGB", size, "white"), 0.6)
        faded.paste(Image.new("RGB", size, (207, 34, 46)), mask=mask)
        target.parent.mkdir(parents=True, exist_ok=True)
        faded.save(target, quality=60)
    return share


def compare(shots: Path, baseline: Path, diffs: Path) -> tuple[list[tuple[str, float]], list[str]]:
    changed, new = [], []
    for after in sorted(shots.rglob("*.jpg")):
        name = after.relative_to(shots).as_posix()
        before = baseline / name
        if not before.exists():
            new.append(name)
        elif (share := difference(before, after, diffs / name)) >= CHANGED_SHARE:
            changed.append((name, share))
    return sorted(changed, key=lambda item: -item[1]), new


def replace_baseline(shots: Path, baseline: Path) -> None:
    if any(shots.rglob("*.jpg")):
        shutil.rmtree(baseline, ignore_errors=True)
        shutil.copytree(shots, baseline)
