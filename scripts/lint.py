import ast
import io
import re
import subprocess
import sys
import tokenize
from pathlib import Path

EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\ufe0f]")
HASH_COMMENT = re.compile(r"""^(?:[^#'"]|'[^']*'|"(?:\\.|[^"\\])*")*?(?<![^\s])#""")
HASH_SUFFIXES = {".sh", ".ps1", ".yml", ".yaml", ".toml", ".ini", ".bazel", ".bzl", ".in", ".txt"}
HASH_NAMES = {".gitignore", ".bazelrc", ".bazelversion", ".yamllint", "BUILD", "WORKSPACE"}
CODE_FENCES = {"python", "bash", "sh", "yaml", "starlark"}
DESIGN_DOC = Path("docs/system-design.md")
BINARY_SUFFIXES = {".png", ".jpg", ".gif", ".woff2"}


def python_comments(text: str) -> list[int]:
    lines = [
        token.start[0]
        for token in tokenize.generate_tokens(io.StringIO(text).readline)
        if token.type == tokenize.COMMENT
    ]
    for node in ast.walk(ast.parse(text)):
        documented = isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
        if documented and ast.get_docstring(node) is not None:
            lines.append(node.body[0].lineno)
    return lines


def markdown_comments(text: str) -> list[int]:
    lines, fence = [], None
    for number, line in enumerate(text.splitlines(), 1):
        if marker := re.match(r"\s*```(\w*)", line):
            fence = None if fence is not None else marker.group(1)
        elif (fence in CODE_FENCES and HASH_COMMENT.match(line)) or (
            fence is None and line.lstrip().startswith("<!--")
        ):
            lines.append(number)
    return lines


def comment_lines(path: Path, text: str) -> list[int]:
    if path.suffix == ".py":
        return python_comments(text)
    if path.suffix == ".md":
        return markdown_comments(text)
    if path.suffix in HASH_SUFFIXES or path.name in HASH_NAMES:
        return [n for n, line in enumerate(text.splitlines(), 1) if HASH_COMMENT.match(line)]
    return []


def problems(files: list[Path]) -> list[str]:
    found = []
    design = DESIGN_DOC.read_text(encoding="utf-8") if DESIGN_DOC.exists() else ""
    for path in files:
        if path.suffix in BINARY_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8")
        found += [f"{path}:{n}: comment or docstring" for n in comment_lines(path, text)]
        found += [f"{path}:{n}: emoji" for n, line in enumerate(text.splitlines(), 1) if EMOJI.search(line)]
        is_component = path.suffix in (".py", ".sh", ".ps1") or path.parts[:2] == (".github", "workflows")
        if is_component and path.name not in design:
            found.append(f"{path}: not described in {DESIGN_DOC}")
    return found


def tracked_files() -> list[Path]:
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard"]
    names = subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()
    return [path for name in names if (path := Path(name)).is_file() and path.name != "MODULE.bazel.lock"]


def main() -> int:
    found = problems(tracked_files())
    print("\n".join(found) if found else "No comments, emojis, or undocumented components.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
