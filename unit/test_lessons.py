from pathlib import Path

import lessons

SITE = "https://shop.test/page"


def test_notes_are_kept_per_site_and_can_be_forgotten(tmp_path: Path) -> None:
    memory = lessons.path_for(tmp_path / "history.jsonl")
    lessons.add(memory, SITE, "The menu is behind  the moon.", [])
    lessons.add(memory, SITE, "the menu is behind the moon.", [])

    assert lessons.load(memory, "https://shop.test/") == ["the menu is behind the moon."]
    assert lessons.load(memory, "https://other.test/") == []
    assert "menu" in lessons.preface(lessons.load(memory, SITE))
    assert lessons.forget(memory, SITE)
    assert not lessons.forget(memory, SITE)


def test_sign_in_details_and_addresses_are_not_remembered(tmp_path: Path) -> None:
    memory = tmp_path / "learned.json"
    lessons.add(memory, SITE, "Sign in with hunter2secret.", ["hunter2secret"])
    lessons.add(memory, SITE, "Help is at jane@shop.test today.", [])

    assert lessons.load(memory, SITE) == ["Help is at [email] today."]


def test_only_the_newest_notes_are_kept(tmp_path: Path) -> None:
    memory = tmp_path / "learned.json"
    for number in range(lessons.LIMIT + 5):
        lessons.add(memory, SITE, f"note {number}", [])

    assert len(lessons.load(memory, SITE)) == lessons.LIMIT
    assert lessons.load(memory, SITE)[-1] == f"note {lessons.LIMIT + 4}"


def test_a_damaged_memory_is_ignored(tmp_path: Path) -> None:
    (tmp_path / "learned.json").write_text("not json")

    assert lessons.load(tmp_path / "learned.json", SITE) == []
