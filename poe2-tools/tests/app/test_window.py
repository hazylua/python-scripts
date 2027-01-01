import json
import os
from importlib.resources import files

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import self_qt
from PySide6.QtWidgets import QApplication, QWidget
from self_qt import GlyphButton, NavItem, Select

from poe2_tools.app import place
from poe2_tools.app.settings import Choice
from poe2_tools.app.tools import TOOLS
from poe2_tools.app.window import Actions, ToolWindow

GRABBER, BUFFS = TOOLS


@pytest.fixture(scope="module", autouse=True)
def app():
    app = QApplication.instance() or QApplication([])
    self_qt.install(app)
    return app


@pytest.fixture
def chosen():
    return []


@pytest.fixture
def window(chosen):
    choices = {GRABBER: Choice(True, "F7"), BUFFS: Choice(True, "F6")}
    actions = Actions(lambda tool, choice: chosen.append((tool, choice)), lambda *_press: None, lambda _tool: ["F2"])
    window = ToolWindow(choices, actions)
    window.show()
    yield window
    window.hide()


def find(window, kind, name):
    return next(widget for widget in window.findChildren(kind) if widget.accessibleName() == name and widget.isVisible())


def test_opens_each_tool_from_the_sidebar(window):
    items = window.findChildren(NavItem)
    assert [item.text() for item in items] == [GRABBER.name, BUFFS.name]
    items[1].click()
    assert find(window, Select, f"{BUFFS.key_label}: F6")


def test_keeps_the_key_when_a_tool_is_turned_off_and_on(window, chosen):
    keys = find(window, Select, f"{GRABBER.key_label}: F7")
    keys.chosen.emit("F2")
    find(window, GlyphButton, "Turn off").click()
    find(window, GlyphButton, "Turn on").click()
    assert chosen == [(GRABBER, Choice(True, "F2")), (GRABBER, Choice(False, "F2")), (GRABBER, Choice(True, "F2"))]


def test_goes_back_to_the_last_message_after_a_passing_one(window):
    message = find(window, self_qt.Message, "")
    window.show_failure(GRABBER, "Not running")
    window.show_passing(GRABBER, "Playing")
    assert message.accessibleName() == "Playing"
    window.end_passing(GRABBER)
    assert message.accessibleName() == "Not running"


def test_every_message_fits_in_the_space_kept_for_it(window):
    messages = json.loads(files("poe2_tools").joinpath("locales", "en.json").read_text(encoding="utf-8"))
    fields = {"key": "F12", "path": r"output\errors.log", "name": "Buff 12", "title": "Kraken Blow, Shrine Sceptre"}
    shown = find(window, self_qt.Message, "")
    for key, words in messages.items():
        if ".session." in key or ".capture." in key or ".watch." in key or key.startswith("app."):
            shown.show_message(words.format(count=12, number=1, **fields))
            assert shown.toolTip() == "", key


def test_opens_where_it_was(tmp_path):
    moved, opened = QWidget(), QWidget()
    moved.move(120, 80)
    place.save(tmp_path / "place", moved)
    place.restore(tmp_path / "place", opened)
    assert opened.pos() == moved.pos()
    place.restore(tmp_path / "missing", opened)
