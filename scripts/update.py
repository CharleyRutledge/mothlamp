import os
import subprocess
import sys
import time
from pathlib import Path

DAY = 24 * 60 * 60
UNFINISHED = "mothlamp-setup-unfinished"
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


def newest_release(root: Path) -> str:
    tags = git(root, "tag", "--list", "v[0-9]*", "--sort=-v:refname", seconds=5)
    return next(iter(tags.stdout.split()), "")


def behind(root: Path) -> bool:
    if release := newest_release(root):
        return git(root, "merge-base", "--is-ancestor", release, "HEAD", seconds=5).returncode == 1
    commits = git(root, "rev-list", "--count", "HEAD..@{upstream}", seconds=5)
    return commits.returncode == 0 and commits.stdout.strip() != "0"


def download(root: Path) -> subprocess.CompletedProcess:
    fetched = git(root, "fetch", "--tags", "--quiet")
    if fetched.returncode != 0 or not behind(root):
        return fetched
    if release := newest_release(root):
        return git(root, "checkout", "--quiet", "--detach", release)
    return git(root, "merge", "--ff-only", "--quiet", "@{upstream}")


def available(root: Path, max_age: int = DAY) -> bool:
    if os.environ.get("MOTHLAMP_NO_UPDATE_CHECK"):
        return False
    fetched = root / ".git" / "FETCH_HEAD"
    try:
        if not fetched.exists() or time.time() - fetched.stat().st_mtime >= max_age:
            git(root, "fetch", "--tags", "--quiet", seconds=5)
        return behind(root)
    except (OSError, subprocess.SubprocessError):
        return False


def update(root: Path) -> int:
    unfinished = root / ".git" / UNFINISHED
    try:
        before = git(root, "rev-parse", "HEAD")
        started = unfinished.exists()
        if before.returncode == 0:
            unfinished.touch()
        pulled = download(root) if before.returncode == 0 else before
        after = git(root, "rev-parse", "HEAD")
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Could not update: {error}", file=sys.stderr)
        return 1
    if (pulled.returncode != 0 or before.stdout == after.stdout) and not started:
        unfinished.unlink(missing_ok=True)
    if pulled.returncode != 0:
        reason = (pulled.stderr.strip().splitlines() or ["git failed"])[-1]
        print(f"Could not update: {reason}\nRunning the install line again also updates.", file=sys.stderr)
        return 1
    if before.stdout == after.stdout and not started:
        print("Mothlamp is already up to date.")
        return 0
    print("Finishing the last update." if before.stdout == after.stdout else "Downloaded the new version.")
    code = subprocess.call([sys.executable, str(root / "scripts" / "cli.py"), "setup"])
    if code == 0:
        unfinished.unlink(missing_ok=True)
    else:
        print("The update is not finished. Run it again to retry.", file=sys.stderr)
    return code
