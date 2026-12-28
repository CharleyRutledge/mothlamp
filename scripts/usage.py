import contextlib
import html
import json
from datetime import UTC, datetime
from pathlib import Path

LONG_PROMPT = {"claude-haiku-5-5": (100_000, 5)}
PRICES = {
    "claude-haiku-5-5": {"input": 0.1, "output": 0.5, "cache_write": 0.125, "cache_read": 0.01},
    "claude-sonnet-5-6": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.1},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.1},
    "claude-sonnet-5": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.2},
    "claude-opus-5-6": {"input": 4.0, "output": 20.0, "cache_write": 5.0, "cache_read": 0.2},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_write": 5.0, "cache_read": 0.2},
    "claude-opus-4-8": {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.5},
}
TOKEN_FIELDS = {
    "input": "input_tokens",
    "output": "output_tokens",
    "cache_write": "cache_creation_input_tokens",
    "cache_read": "cache_read_input_tokens",
}
NEEDED = {"when", "scenario", "verdict", "seconds", "cost", "turns", "pages", "checks"}
COLUMNS = ["When (UTC)", "Scenario", "Verdict", "Time", "Cost", "Turns", "Looked at", "Looked for"]


def tokens_in(response: object) -> dict[str, int]:
    used = getattr(response, "usage", None)
    return {kind: getattr(used, name, None) or 0 for kind, name in TOKEN_FIELDS.items()}


def cost(model: str, tokens: dict[str, int]) -> float | None:
    price = PRICES.get(model)
    if price is None:
        return None
    limit, times = LONG_PROMPT.get(model, (0, 1))
    prompt = sum(tokens[kind] for kind in TOKEN_FIELDS if kind != "output")
    factor = times if prompt > limit else 1
    return factor * sum(tokens[kind] * price[kind] for kind in TOKEN_FIELDS) / 1_000_000


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d %H:%M")


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        with contextlib.suppress(ValueError):
            record = json.loads(line)
            if isinstance(record, dict) and record.keys() >= NEEDED:
                records.append(record)
    return records


def append(path: Path, record: dict) -> list[dict]:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")
    return load(path)


def money(value: float | None) -> str:
    return "unknown" if value is None else f"${value:.4f}"


def totals(records: list[dict]) -> list[str]:
    if not records:
        return ["No runs yet."]
    spent = sum(record["cost"] or 0 for record in records)
    seconds = sum(record["seconds"] for record in records)
    unpriced = sum(1 for record in records if record["cost"] is None)
    passed = sum(1 for record in records if record["verdict"] == "passed")
    lines = [
        f"Runs: {len(records)}, passed: {passed}",
        f"Estimated cost: {money(spent)} in total, {money(spent / len(records))} a run",
        f"Time: {seconds / 60:.1f} minutes in total, {seconds / len(records):.0f} seconds a run",
    ]
    if unpriced:
        lines.append(f"{unpriced} runs have no known price and are not in the cost.")
    return lines


def by_month(records: list[dict]) -> list[list[str]]:
    months: dict[str, list[dict]] = {}
    for record in records:
        months.setdefault(record["when"][:7], []).append(record)
    return [
        [
            month,
            str(len(runs)),
            money(sum(run["cost"] or 0 for run in runs)),
            f"{sum(run['seconds'] for run in runs) / 60:.1f} min",
        ]
        for month, runs in sorted(months.items(), reverse=True)
    ]


def row(record: dict) -> list[str]:
    checks = [f"{check['text']} ({'found' if check['found'] else 'not found'})" for check in record["checks"]]
    return [
        record["when"],
        record["scenario"],
        record["verdict"],
        f"{record['seconds']:.0f}s",
        money(record["cost"]),
        str(record["turns"]),
        "; ".join(record["pages"]) or "nothing",
        "; ".join(checks) or "nothing",
    ]


def cell(text: str) -> str:
    return html.escape(" ".join(text.split()), quote=False).replace("|", "&#124;")


def markdown_table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *[[cell(value) for value in line] for line in rows]]
    return "\n".join(f"| {' | '.join(line)} |" for line in lines)


def markdown(records: list[dict]) -> str:
    parts = ["# Agent runs", "\n".join(f"- {line}" for line in totals(records))]
    parts.append(markdown_table(["Month", "Runs", "Estimated cost", "Time"], by_month(records)))
    parts.append(markdown_table(COLUMNS, [row(record) for record in reversed(records)]))
    return "\n\n".join(parts) + "\n"


def html_table(header: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{html.escape(value)}</th>" for value in header)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in line) + "</tr>" for line in rows
    )
    return f"<table><tr>{head}</tr>{body}</table>"


def page(records: list[dict]) -> str:
    return "\n".join(
        [
            "<!doctype html><meta charset=utf-8><title>Agent runs</title>",
            "<style>body{font:14px/1.5 system-ui,sans-serif;margin:2rem}"
            "table{border-collapse:collapse;margin:1rem 0}"
            "td,th{border:1px solid #d0d7de;padding:.3rem .6rem;text-align:left;vertical-align:top}</style>",
            "<h1>Agent runs</h1>",
            "<ul>" + "".join(f"<li>{html.escape(line)}</li>" for line in totals(records)) + "</ul>",
            html_table(["Month", "Runs", "Estimated cost", "Time"], by_month(records)),
            html_table(COLUMNS, [row(record) for record in reversed(records)]),
        ]
    )
