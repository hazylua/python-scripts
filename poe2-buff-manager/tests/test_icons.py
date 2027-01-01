import pytest
from scenes import SIZE, draw_scene, middle_of, slot

from poe2_buff_manager import icons


def picture_of(art):
    return icons.cut_picture(draw_scene((art, 0, 0)), icons.Box(*slot(0, 0), *(side + SIZE for side in slot(0, 0))))


def bar_of(*buffs, **options):
    return draw_scene(*buffs, **options)[:270, :972]


@pytest.mark.parametrize("nudge", [(-20, -20), (0, 0), (20, 20), (-20, 20)])
@pytest.mark.parametrize("place", [(0, 0), (1, 0), (2, 0), (0, 1)])
def test_finds_the_icon_wherever_the_cursor_is_on_it(place, nudge):
    screen = draw_scene((1, 0, 0), (2, 1, 0), (3, 2, 0), (4, 0, 1))
    x, y = middle_of(*place)
    found = icons.find_icon(screen, (x + nudge[0], y + nudge[1]))
    left, top = slot(*place)
    assert found is not None
    assert abs(found.left - left) <= 3
    assert abs(found.top - top) <= 3


@pytest.mark.parametrize("cursor", [(900, 600), (0, 0), (1919, 1079)])
def test_finds_no_icon_on_the_ground_or_at_the_screen_edges(cursor):
    assert icons.find_icon(draw_scene(), cursor) is None


def test_follows_an_icon_that_moved_over():
    last = icons.find_picture(bar_of((1, 0, 0), (2, 1, 0)), picture_of(2), None)
    moved = icons.find_picture(bar_of((2, 0, 0)), picture_of(2), last)
    assert last is not None
    assert moved is not None
    assert last.left - moved.left == slot(1, 0)[0] - slot(0, 0)[0]


@pytest.mark.parametrize("light", [20, 120, 200])
def test_finds_an_icon_over_any_ground(light):
    assert icons.find_picture(bar_of((3, 4, 1), light=light), picture_of(3), None)


def test_does_not_take_another_icon_for_it():
    last = icons.find_picture(bar_of((1, 0, 0)), picture_of(1), None)
    others = bar_of(*((art, art - 2, 0) for art in range(2, 12)))
    assert icons.find_picture(others, picture_of(1), last) is None
