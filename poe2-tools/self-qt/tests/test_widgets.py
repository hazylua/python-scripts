import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontInfo
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import self_qt
from self_qt import theme, tokens, wordmark


@pytest.fixture(scope="session")
def app():
    app = QApplication([])
    self_qt.install(app)
    return app


@pytest.fixture
def window(app):
    window = self_qt.Window("Notes", 520)
    window.column.addWidget(self_qt.TopBar("notes"))
    yield window
    window.hide()


@pytest.mark.parametrize(("name", "width"), [("rewind", 423.25), ("my-history", 552.66), ("rocky-v2", 469.34)])
def test_composes_a_wordmark_as_wide_as_self_does(name, width):
    assert wordmark.compose(name, tokens.LIGHT).width == pytest.approx(width, abs=0.02)


def test_loads_the_font(app):
    assert QFontInfo(theme.sans(14)).family() == "IBM Plex Sans"


def test_grows_with_a_long_status_and_keeps_its_width(window):
    status = self_qt.StatusLine()
    status.show_status("Syncing", "success")
    self_qt.add_section(window, "Sync").addWidget(status)
    window.show()
    QTest.qWait(20)
    short = window.height()
    status.show_status("A long line that says what went wrong. " * 6, "danger")
    QTest.qWait(20)
    assert window.width() == 520
    assert window.height() > short
    status.show_status("Synced", "success")
    QTest.qWait(20)
    assert window.height() == short


def test_switches_with_the_mouse_and_the_keyboard(window):
    switch = self_qt.Switch("Sync", is_on=False)
    self_qt.add_section(window, "Sync", [switch])
    window.show()
    changes = []
    switch.toggled.connect(changes.append)
    QTest.mouseClick(switch, Qt.MouseButton.LeftButton)
    QTest.keyClick(switch, Qt.Key.Key_Space)
    QTest.keyClick(switch, Qt.Key.Key_Return)
    assert changes == [True, False, True]


def test_picks_from_the_list_with_the_keyboard(app, window):
    select = self_qt.Select("Key", "F2", 96)
    select.options = ["F1", "F2", "F3"]
    self_qt.add_section(window, "Sync").addWidget(select)
    window.show()
    chosen = []
    select.chosen.connect(chosen.append)
    for keys in ([Qt.Key.Key_Return], [Qt.Key.Key_Down, Qt.Key.Key_Return], [Qt.Key.Key_Up, Qt.Key.Key_Escape]):
        QTest.keyClick(select, Qt.Key.Key_Space)
        options = app.activePopupWidget().findChild(self_qt.widgets.QListWidget)
        for key in keys:
            QTest.keyClick(options, key)
        assert app.activePopupWidget() is None
    assert chosen == ["F3"]
    assert select.accessibleName() == "Key: F3"
