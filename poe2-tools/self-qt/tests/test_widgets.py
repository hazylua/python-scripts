import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, Qt
from PySide6.QtGui import QFontInfo, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import self_qt
from self_qt import theme, tokens, wordmark


@pytest.fixture(scope="session")
def app():
    app = QApplication.instance() or QApplication([])
    self_qt.install(app)
    return app


@pytest.fixture
def window(app):
    window = self_qt.WidgetWindow("Notes", "notes", "Hide", 400, 300, 120)
    yield window
    window.hide()


@pytest.mark.parametrize(("name", "width"), [("rewind", 423.25), ("my-history", 552.66), ("rocky-v2", 469.34)])
def test_composes_a_wordmark_as_wide_as_self_does(name, width):
    assert wordmark.compose(name, tokens.LIGHT).width == pytest.approx(width, abs=0.02)


def test_loads_the_font(app):
    assert QFontInfo(theme.sans(14)).family() == "IBM Plex Sans"


def test_has_round_see_through_corners(window):
    window.show()
    picture = window.grab().toImage()
    assert picture.pixelColor(0, 0).alpha() == 0
    assert picture.pixelColor(200, 200).name() == theme.colors().surface


def test_hides_instead_of_closing(window):
    window.show()
    closed = []
    window.closed.connect(lambda: closed.append(True))
    window.findChild(self_qt.GlyphButton).click()
    assert closed == [True]
    assert window.isVisible()


def test_cuts_a_message_that_is_too_long_and_shows_it_in_the_tooltip(window):
    message = self_qt.Message(2)
    window.sheet.addWidget(message)
    window.show()
    height = message.height()
    message.show_message("Synced")
    assert message.toolTip() == ""
    message.show_message("A long line that says what went wrong. " * 6, "danger")
    assert message.toolTip()
    assert message.height() == height


def test_draws_tiles_for_pictures_and_rows_for_names(window):
    entries = self_qt.Entries("Notes", "No notes")
    window.sheet.addWidget(entries)
    window.show()
    entries.show_entries([self_qt.Entry("One"), self_qt.Entry("Two")])
    first, second = (entries.visualItemRect(entries.item(row)) for row in range(2))
    assert first.bottom() < second.top()
    entries.show_entries([self_qt.Entry(name, png(), True) for name in ("One", "Two")])
    first, second = (entries.visualItemRect(entries.item(row)) for row in range(2))
    assert first.top() == second.top()
    entries.show_entries([])
    assert entries.count() == 0
    window.grab()


def test_picks_from_the_list_with_the_keyboard(app, window):
    select = self_qt.Select("Key", "F2", 96)
    select.options = ["F1", "F2", "F3"]
    window.sheet.addWidget(select)
    window.show()
    chosen = []
    select.chosen.connect(chosen.append)
    for keys in ([Qt.Key.Key_Return], [Qt.Key.Key_Down, Qt.Key.Key_Return], [Qt.Key.Key_Up, Qt.Key.Key_Escape]):
        QTest.keyClick(select, Qt.Key.Key_Space)
        options = app.activePopupWidget().findChild(self_qt.select.QListWidget)
        for key in keys:
            QTest.keyClick(options, key)
        assert app.activePopupWidget() is None
    assert chosen == ["F3"]
    assert select.accessibleName() == "Key: F3"


def png() -> bytes:
    image = QImage(48, 48, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.red)
    buffer = QBuffer()
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())
