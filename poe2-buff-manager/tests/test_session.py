import pytest
from scenes import draw_scene, middle_of

from poe2_buff_manager import session
from poe2_buff_manager.icons import Box
from poe2_buff_manager.names import Line
from poe2_buff_manager.pictures import Folder


class FakeDesktop:
    def __init__(self):
        self.screen = draw_scene()
        self.is_in_front = True
        self.pointer = (0, 0)
        self.tooltip = None
        self.time = 0.0
        self.prepared = []
        self.said = []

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
            click=lambda: None,
            prepare=self.prepared.append,
            say=self.said.append,
            clock=lambda: self.time,
            show=lambda _line: None,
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


def test_says_when_a_captured_buff_runs_out(fake, watching):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0))
    capture(fake, watching, "ONSLAUGHT", 1)
    play(fake, watching, draw_scene((1, 0, 0), (2, 1, 0)), 3)
    assert fake.said == ["Onslaught added"]
    assert fake.prepared == ["Onslaught out"]
    play(fake, watching, draw_scene((1, 0, 0)), 3)
    assert fake.said == ["Onslaught added", "Onslaught out"]


def test_says_it_again_when_the_buff_comes_back_and_runs_out(fake, watching):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    for _ in range(2):
        play(fake, watching, draw_scene((1, 3, 0), (2, 0, 0)), 2)
        play(fake, watching, draw_scene((2, 0, 0)), 2)
    assert fake.said.count("Onslaught out") == 2


def test_stays_quiet_while_icons_move_or_flicker(fake, watching):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    for column in (0, 4, 2):
        play(fake, watching, draw_scene((1, column, 0)), 1)
        play(fake, watching, draw_scene(), 0.3)
    assert fake.said == ["Onslaught added"]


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
    assert fake.said == ["Onslaught added"]


def test_says_a_buff_ended_during_a_loading_screen(fake, watching):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, watching, "ONSLAUGHT", 0)
    play(fake, watching, draw_scene((1, 0, 0)), 1)
    play(fake, watching, draw_scene(hud=False), 5)
    play(fake, watching, draw_scene(), 3)
    assert fake.said == ["Onslaught added", "Onslaught out"]


def test_does_not_announce_a_buff_it_has_not_seen_since_starting(fake, tmp_path):
    fake.screen = draw_scene((1, 0, 0))
    capture(fake, session.Watching(Folder(tmp_path)), "ONSLAUGHT", 0)
    play(fake, session.Watching(Folder(tmp_path)), draw_scene(), 3)
    assert fake.said == ["Onslaught added"]


def test_uses_the_file_name_and_forgets_deleted_files(fake, watching, tmp_path):
    fake.screen = draw_scene((1, 0, 0), (2, 1, 0))
    capture(fake, watching, None, 0)
    capture(fake, watching, None, 1)
    assert fake.said == ["Buff 1 added", "Buff 2 added"]
    (tmp_path / "buffs" / "Buff 1.png").rename(tmp_path / "buffs" / "Rage.png")
    (tmp_path / "buffs" / "Buff 2.png").unlink()
    play(fake, watching, fake.screen, 3)
    play(fake, watching, draw_scene(), 1)
    assert fake.said[2:] == ["Rage out"]


def test_adds_nothing_when_there_is_no_icon_under_the_cursor(fake, watching, tmp_path):
    fake.pointer = (900, 600)
    session.capture_buff(fake.as_desktop(), watching)
    assert fake.said == ["No buff here"]
    assert list(tmp_path.iterdir()) == []
