import mascot


def test_every_frame_has_the_same_size_and_one_lamp() -> None:
    for tick in range(mascot.ORBIT_FRAMES):
        lines = mascot.frame(tick, color=False)
        assert len(lines) == mascot.HEIGHT
        assert all(len(line) == mascot.WIDTH for line in lines)
        assert "[___]" in "".join(lines)


def test_the_moth_flies_in_front_of_and_behind_the_lamp() -> None:
    sides = {mascot.moth_position(tick)[2] for tick in range(mascot.ORBIT_FRAMES)}
    assert sides == {True, False}
    seen = sum("o" in "".join(mascot.frame(tick, color=False)) for tick in range(mascot.ORBIT_FRAMES))
    assert seen > mascot.ORBIT_FRAMES / 2


def test_the_flame_never_changes_and_the_wings_flap_slowly() -> None:
    assert mascot.FRAME_SECONDS * mascot.FLAP_FRAMES >= 1
    assert all("(@)" in "".join(mascot.frame(tick, color=False)) for tick in range(9, 27))


def test_the_moth_can_be_kept_still(monkeypatch) -> None:
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    monkeypatch.setenv("MOTHLAMP_STILL", "1")
    assert not mascot.animated()
