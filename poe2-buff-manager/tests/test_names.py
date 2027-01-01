import pytest

from poe2_buff_manager.icons import Box
from poe2_buff_manager.names import Line, pick_name, tidy_name

ICON = Box(90, 5, 138, 53)


def line(text, left, top, right, bottom):
    return Line(text, Box(left, top, right, bottom))


def test_takes_the_first_line_of_the_tooltip_beside_the_icon():
    lines = [
        line("0:03", 458, 59, 492, 76),
        line("Your hits shatter enemies", 99, 103, 310, 127),
        line("HERALD OF ICE", 134, 77, 275, 99),
        line("THE SIEGE OF ORIATH", 800, 300, 1000, 320),
    ]
    assert pick_name(lines, ICON, 1080) == "Herald of Ice"


def test_joins_a_name_read_in_two_pieces():
    lines = [line("SKIN", 205, 78, 250, 99), line("BARK", 150, 77, 195, 99)]
    assert pick_name(lines, ICON, 1080) == "Bark Skin"


@pytest.mark.parametrize(
    "lines",
    [
        [],
        [line("0:13", 90, 60, 130, 76), line("3", 100, 50, 110, 60)],
        [line("A CALL TO ARMS", 900, 400, 1080, 420)],
    ],
)
def test_finds_no_name_without_a_tooltip(lines):
    assert pick_name(lines, ICON, 1080) is None


@pytest.mark.parametrize(
    ("read", "tidy"),
    [
        ("ARCHON OF UNDEATH", "Archon of Undeath"),
        ("Tailwind", "Tailwind"),
        ("ATZIRI’S GIFT", "Atziri's Gift"),
        ('CON/FLUX: "X"', "Con Flux X"),
        ("...", ""),
    ],
)
def test_tidies_names_so_they_can_be_file_names(read, tidy):
    assert tidy_name(read) == tidy
