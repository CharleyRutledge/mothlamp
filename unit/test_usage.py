import json
from pathlib import Path

import pytest
import usage


def tokens(prompt: int) -> dict[str, int]:
    return {"input": prompt, "output": 0, "cache_write": 0, "cache_read": 0}


def test_a_very_long_prompt_costs_more() -> None:
    assert usage.cost("claude-haiku-5-5", tokens(100_000)) == pytest.approx(0.01)
    assert usage.cost("claude-haiku-5-5", tokens(200_000)) == pytest.approx(0.1)


def test_damaged_history_lines_are_skipped(tmp_path: Path) -> None:
    good = dict.fromkeys(usage.NEEDED, "")
    history = tmp_path / "history.jsonl"
    history.write_text(f'{{bad\n{json.dumps(good)}\n{{"when": "2026"}}\n[]\n')

    assert usage.load(history) == [good]


def test_short_values_stay_on_one_line():
    table = usage.html_table(["Verdict", "Address"], [["could not check", "https://shop.test/basket"]])
    assert "<td class=short>could not check</td>" in table
    assert "<td>https://shop.test/basket</td>" in table
