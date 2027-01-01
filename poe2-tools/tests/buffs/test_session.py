import pytest
from scenes import draw_scene, middle_of

from poe2_tools.buffs import session, tunes
from poe2_tools.buffs.icons import Box
from poe2_tools.buffs.names import Line
from poe2_tools.buffs.pictures import Folder


class FakeDesktop:
    def __init__(self):
        self.screen = draw_scene()
        self.is_in_front = True
        self.pointer = (0, 0)
        self.tooltip = None
        self.time = 0.0
        self.played = []
        self.shown = []
        self.entries = ()

    def take_picture(self, area):
        return self.screen[area.top : area.top + area.height, area.left : area.left + area.width]

    def read_lines(self, _image):
        return [Line(self.tooltip, Box(40, 70, 200, 92))] if self.tooltip else []

    def as_desktop(self):
        return session.Desktop(
            find_game=lambda: session.GameWindow(0, 0, 1920, 1080) if self.is_in_front else None,
            take_picture=self.take_picture,
            cursor=lambda: self.pointer,
            read_lines=self.read_lines,
            play=self.played.append,
            clock=lambda: self.time,
            show=self.shown.append,
            show_entries=lambda entries: setattr(self, "entries", entries),
        )


@pytest.fixture
def fake():
    return FakeDesktop()


@pytest.fixture
def watching(tmp_path):
    return session.Watching(Folder(tmp_path))


def capture(fake, watching, name, column):
    fake.tooltip, fake.pointer = name, middle_of(column, 0)
    session.capture_buff(fake.as_desktop(), watching)


def play(fake, watching, screen, seconds):
    fake.screen = screen
    for _ in range(round(seconds / 0.15)):
        fake.time += 0.15
        session.check_buffs(fake.as_desktop(), watching)


def alerts(fake):
    return [line for line in fake.shown if line.endswith((" on", " out"))]


def test_plays_the_low_tune_when_a_captured_buff_runs_out(fake, watching):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0))
    capture(fake, watching, "ONSLAUGHT", 1)
    play(fake, watching, draw_scene((1, 0, 0), (2, 1, 0)), 3)
    assert fake.played == [tunes.render_tick(), tunes.render_introduction(tunes.TUNES[0])]
    play(fake, watching, draw_scene((1, 0, 0)), 3)
    assert fake.played[2:] == [tunes.render_end(tunes.TUNES[0])]
    assert alerts(fake) == ["Onslaught out"]


def test_plays_the_high_tune_when_the_buff_comes_back(fake, watching):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    play(fake, watching, draw_scene((2, 0, 0)), 3)
    play(fake, watching, draw_scene((1, 3, 0), (2, 0, 0)), 2)
    play(fake, watching, draw_scene((2, 0, 0)), 2)
    low, high = tunes.render_end(tunes.TUNES[0]), tunes.render_start(tunes.TUNES[0])
    assert fake.played[2:] == [low, high, low]
    assert alerts(fake) == ["Onslaught out", "Onslaught on", "Onslaught out"]


def test_lights_up_the_buffs_that_are_on(fake, watching, tmp_path):
    both = draw_scene((1, 0, 0), (2, 1, 0))
    fake.screen = both
    capture(fake, watching, "ONSLAUGHT", 0)
    capture(fake, watching, "RAGE", 1)
    play(fake, watching, both, 3)
    assert [(entry.name, entry.is_on) for entry in fake.entries] == [("Onslaught", True), ("Rage", True)]
    play(fake, watching, draw_scene((2, 1, 0)), 3)
    assert [entry.is_on for entry in fake.entries] == [False, True]
    saved = session.read_entries(Folder(tmp_path))
    assert [(entry.name, entry.picture, entry.is_on) for entry in saved] == [
        (entry.name, entry.picture, False) for entry in fake.entries
    ]


def test_stays_quiet_while_icons_move_or_flicker(fake, watching):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    for column in (0, 4, 2):
        play(fake, watching, draw_scene((1, column, 0)), 1)
        play(fake, watching, draw_scene(), 0.3)
    assert alerts(fake) == []


def test_stays_quiet_during_loading_screens_and_outside_the_game(fake, watching):
    buff = draw_scene((1, 0, 0))
    fake.screen = buff
    capture(fake, watching, "ONSLAUGHT", 0)
    play(fake, watching, buff, 1)
    play(fake, watching, draw_scene(hud=False, light=200), 5)
    play(fake, watching, draw_scene(), 1)
    play(fake, watching, buff, 1)
    fake.is_in_front = False
    play(fake, watching, draw_scene(), 5)
    assert alerts(fake) == []


def test_reports_a_buff_that_ended_during_a_loading_screen(fake, watching):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    play(fake, watching, draw_scene((1, 0, 0)), 1)
    play(fake, watching, draw_scene(hud=False), 5)
    play(fake, watching, draw_scene(), 3)
    assert alerts(fake) == ["Onslaught out"]


@pytest.mark.parametrize("buffs", [(), ((1, 0, 0),)])
def test_starts_quietly_whether_or_not_the_buff_is_already_on(fake, tmp_path, buffs):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, session.Watching(Folder(tmp_path)), "ONSLAUGHT", 0)
    restarted = session.Watching(Folder(tmp_path))
    play(fake, restarted, draw_scene(*buffs), 4)
    assert alerts(fake) == []
    play(fake, restarted, draw_scene() if buffs else draw_scene((1, 0, 0)), 2)
    assert alerts(fake) == ["Onslaught out" if buffs else "Onslaught on"]


def test_gives_each_buff_its_own_tune_and_keeps_it(fake, watching, tmp_path):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0), (3, 2, 0))
    for column, name in enumerate(["ONSLAUGHT", "TAILWIND", "RAGE"]):
        capture(fake, watching, name, column)
    first = {buff.name: buff.tune for buff in watching.buffs.values()}
    assert len(set(first.values())) == 3
    (tmp_path / "buffs" / "Tailwind.png").rename(tmp_path / "buffs" / "Breeze.png")
    (tmp_path / "buffs" / "Onslaught.png").unlink()
    capture(fake, session.Watching(Folder(tmp_path)), "RAGE", 2)
    restarted = session.Watching(Folder(tmp_path))
    play(fake, restarted, fake.screen, 1)
    later = {buff.name: buff.tune for buff in restarted.buffs.values()}
    assert later == {"Breeze": first["Tailwind"], "Rage": first["Rage"]}


def test_keeps_the_tune_of_a_buff_whose_icon_looks_different_now(fake, watching):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    capture(fake, watching, "RAGE", 1)
    fake.screen = draw_scene((1, 0, 0), (4, 1, 0))
    capture(fake, watching, "RAGE", 1)
    assert [buff.tune for buff in watching.buffs.values()] == [tunes.TUNES[0], tunes.TUNES[1]]


def test_plays_every_tune_by_name(fake, watching, tmp_path):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    capture(fake, watching, "RAGE", 1)
    shown, played = [], []
    session.play_all(Folder(tmp_path), played.append, shown.append)
    assert shown == ["Playing the tune of Onslaught", "Playing the tune of Rage"]
    assert played == [tunes.render_introduction(tune) for tune in tunes.TUNES[:2]]


def test_numbers_buffs_whose_name_it_cannot_read(fake, watching):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0))
    capture(fake, watching, None, 0)
    capture(fake, watching, None, 1)
    assert [buff.name for buff in watching.buffs.values()] == ["Buff 1", "Buff 2"]


def test_adds_nothing_when_there_is_no_icon_under_the_cursor(fake, watching, tmp_path):
    fake.pointer = (900, 600)
    session.capture_buff(fake.as_desktop(), watching)
    assert fake.played == [tunes.render_refusal()]
    assert list(tmp_path.iterdir()) == []
