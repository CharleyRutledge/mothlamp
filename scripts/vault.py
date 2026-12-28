import ast
import os
import re
from urllib.parse import quote, quote_plus, urlparse

PLACEHOLDER = re.compile(r"\[password(?: (\d+))?\]")
SPOKEN = re.compile(
    r"\b(?:password|passcode|passphrase|passwd|pin|token|secret|api key)\b"
    r"(\s*[:=]\s*|\s+is\s+|\s+)(\"[^\"]+\"|'[^']+'|\S+)",
    re.I,
)
STRONG = re.compile(r"\d|[!@#$%^&*_+?]\w|[a-z][A-Z]")
SECRET_NAME = re.compile(
    r"(^|[_-])(token|key|apikey|secret|passw(or)?d|pwd|auth|session|sig|signature)$", re.I
)
SECRET_LABEL = re.compile(r"passw|passcode|passphrase|\bpin\b|secret|token", re.I)

_known: dict[int, str] = {}


def clear() -> None:
    _known.clear()


def name(number: int) -> str:
    return "[password]" if number == 1 else f"[password {number}]"


def variable(number: int) -> str:
    return "MOTHLAMP_PASSWORD" if number == 1 else f"MOTHLAMP_PASSWORD_{number}"


def learn(value: str) -> None:
    if value and value not in _known.values():
        _known[max(_known, default=0) + 1] = value


def learn_text(text: str) -> None:
    for joined, found in SPOKEN.findall(text):
        quoted = found[0] in "\"'" and found[-1] == found[0] and len(found) > 2
        value = found[1:-1] if quoted else found.rstrip(".,;:)\"'")
        if quoted or STRONG.search(value) or ":" in joined or "=" in joined:
            learn(value)


def learn_address(address: str) -> None:
    try:
        parts = urlparse(address)
        learn(parts.password or "")
    except ValueError:
        return
    for pair in parts.query.split("&"):
        key, _, value = pair.partition("=")
        if SECRET_NAME.search(key):
            learn(value)


def forms(value: str) -> set[str]:
    return {value, quote(value, safe=""), quote_plus(value)}


def pattern(value: str) -> str:
    plain = len(value) < 4 or value.isalpha()
    return rf"(?<!\w){re.escape(value)}(?!\w)" if plain else re.escape(value)


def hide(text: str) -> str:
    if not _known:
        return text
    names = {form: name(number) for number, value in _known.items() for form in forms(value)}
    longest = sorted(names, key=len, reverse=True)
    search = "|".join([PLACEHOLDER.pattern, *map(pattern, longest)])
    return re.sub(search, lambda found: names.get(found.group(), found.group()), text)


def clean(data):
    if isinstance(data, str):
        return hide(data)
    if isinstance(data, dict):
        return {key: clean(value) for key, value in data.items()}
    if isinstance(data, list):
        return [clean(value) for value in data]
    return data


def numbers(text: str) -> list[int]:
    return sorted({int(found or 1) for found in PLACEHOLDER.findall(text)})


def missing(text: str) -> list[int]:
    for number in numbers(text):
        if number not in _known and (value := os.environ.get(variable(number))):
            _known[number] = value
    return [number for number in numbers(text) if number not in _known]


def supply(number: int, value: str) -> None:
    _known[number] = value


def reveal(data):
    if isinstance(data, str):
        return PLACEHOLDER.sub(lambda found: _known.get(int(found.group(1) or 1), found.group()), data)
    if isinstance(data, dict):
        return {key: reveal(value) for key, value in data.items()}
    if isinstance(data, list):
        return [reveal(value) for value in data]
    return data


class FromEnvironment(ast.NodeTransformer):
    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if not isinstance(node.value, str) or hide(node.value) == node.value:
            return node
        pieces, last = [], 0
        hidden = hide(node.value)
        for found in PLACEHOLDER.finditer(hidden):
            pieces.append(repr(hidden[last : found.start()]))
            pieces.append(f"os.environ[{variable(int(found.group(1) or 1))!r}]")
            last = found.end()
        pieces.append(repr(hidden[last:]))
        joined = " + ".join(piece for piece in pieces if piece != "''")
        return ast.parse(joined, mode="eval").body


def hide_code(code: str) -> str:
    changed = ast.unparse(FromEnvironment().visit(ast.parse(code)))
    return f"import os\n\n{changed}\n" if "os.environ" in changed else code
