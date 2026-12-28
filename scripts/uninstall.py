import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path


def installed_launcher(app: Path, launcher: str) -> Path | None:
    path = Path(launcher) if launcher else None
    if not path or not path.is_file():
        return None
    target = re.search(r'"([^"]*cli\.py)"', path.read_text(errors="replace"))
    script = app / "scripts" / "cli.py"
    if not target or not Path(target.group(1)).is_file() or not os.path.samefile(target.group(1), script):
        return None
    return path


def browser_folder() -> Path:
    if custom := os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        return Path(custom)
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "ms-playwright"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "ms-playwright"
    return Path.home() / ".cache" / "ms-playwright"


def only_playwright_files(folder: Path) -> bool:
    return all(item.name == ".links" or re.fullmatch(r"[a-z_]+-\d+", item.name) for item in folder.iterdir())


def delete_browsers(app: Path) -> None:
    folder = browser_folder()
    python = app / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not folder.is_dir():
        return
    if not python.is_file() or subprocess.call([str(python), "-m", "playwright", "uninstall"]):
        print(f"The browsers could not be removed. Delete this folder yourself: {folder}", file=sys.stderr)
        return
    links = folder / ".links"
    if links.is_dir() and any(links.iterdir()):
        print(f"Browsers that another Playwright project uses were kept in {folder}.")
    elif folder.is_dir() and only_playwright_files(folder):
        delete_folder(folder)


def delete_folder(folder: Path) -> None:
    for parent, folders, files in os.walk(folder):
        for name in folders + files:
            path = os.path.join(parent, name)
            if not os.path.islink(path):
                os.chmod(path, os.stat(path).st_mode | stat.S_IWUSR)
    shutil.rmtree(folder)


def forget_windows_path(folder: Path) -> None:
    import winreg

    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE
    ) as key:
        value, kind = winreg.QueryValueEx(key, "Path")
        unwanted = os.path.normcase(str(folder))
        kept = [part for part in value.split(";") if os.path.normcase(part) != unwanted]
        winreg.SetValueEx(key, "Path", 0, kind, ";".join(kept))


def remove_windows_command(command: Path) -> None:
    folder = command.parent
    if all(item == command for item in folder.iterdir()):
        forget_windows_path(folder)
    later = f'ping -n 3 127.0.0.1 >nul & del /f /q "{command}" & rmdir "{folder}" & rmdir "{folder.parent}"'
    subprocess.Popen(
        f'cmd /d /s /c "{later}"',
        cwd=Path.home(),
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def agreed() -> bool:
    try:
        return input("Delete these? y/n [n] ").strip().lower().startswith("y")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def uninstall(app: Path, launcher: str, keep_browsers: bool, confirmed: bool) -> int:
    command = installed_launcher(app, launcher)
    if not command:
        print("This is not an installed copy, so nothing was deleted.", file=sys.stderr)
        print(
            "Run `mothlamp uninstall`. If it still says this, run the installer again first.", file=sys.stderr
        )
        return 2
    print("This will delete:")
    print(f"  {app}  (the program, its packages and your run reports)")
    print(f"  {command}  (the mothlamp command)")
    if not keep_browsers:
        print(f"  {browser_folder()}  (the browsers Mothlamp downloaded)")
    if not confirmed and not agreed():
        print("Nothing was deleted.")
        return 1
    os.chdir(Path.home())
    if not keep_browsers:
        delete_browsers(app)
    delete_folder(app)
    if os.name == "nt":
        remove_windows_command(command)
    else:
        command.unlink()
    print("Mothlamp is uninstalled.")
    return 0
