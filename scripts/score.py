import json
import sys
from pathlib import Path

import usage


def score(expected: list[dict], records: list[dict]) -> list[str]:
    got = {record["name"]: record for record in records}
    lines, right = [], 0
    for item in expected:
        record = got.get(item["name"], {})
        verdict = record.get("verdict", "not run")
        correct = verdict == item["expect"]
        right += correct
        lines.append(
            f"{'right' if correct else 'WRONG'}  {item['name']}: expected {item['expect']}, got {verdict}, "
            f"{usage.money(record.get('cost'))}, {record.get('seconds', 0):.0f}s"
        )
    cost = sum(record.get("cost") or 0 for record in got.values())
    seconds = sum(record.get("seconds", 0) for record in got.values())
    lines.append(f"SCORE {right} of {len(expected)}, cost {usage.money(cost)}, {seconds:.0f}s")
    return lines


def main() -> int:
    expected = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("\n".join(score(expected, usage.load(Path(sys.argv[2])))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
