import os
import subprocess
import sys
import time
from pathlib import Path

DAY = 24 * 60 * 60
NOTICE = "  A new version of Mothlamp is ready. Leave, then run: {command} update"


def git(root: Path, *arguments: str, seconds: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        timeout=seconds,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        check=False,
    )


def available(root: Path, max_age: int = DAY) -> bool:
    if os.environ.get("MOTHLAMP_NO_UPDATE_CHECK"):
        return False
    fetched = root / ".git" / "FETCH_HEAD"
    try:
        if not fetched.exists() or time.time() - fetched.stat().st_mtime >= max_age:
            git(root, "fetch", "--quiet", seconds=5)
        behind = git(root, "rev-list", "--count", "HEAD..@{upstream}", seconds=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return behind.returncode == 0 and behind.stdout.strip() != "0"


def update(root: Path) -> int:
    try:
        before = git(root, "rev-parse", "HEAD")
        pulled = git(root, "pull", "--ff-only", "--quiet") if before.returncode == 0 else before
        after = git(root, "rev-parse", "HEAD")
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Could not update: {error}", file=sys.stderr)
        return 1
    if pulled.returncode != 0:
        reason = (pulled.stderr.strip().splitlines() or ["git failed"])[-1]
        print(f"Could not update: {reason}\nRunning the install line again also updates.", file=sys.stderr)
        return 1
    if before.stdout == after.stdout:
        print("Mothlamp is already up to date.")
        return 0
    print("Downloaded the new version.")
    return subprocess.call([sys.executable, str(root / "scripts" / "cli.py"), "setup"])
