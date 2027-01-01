import sys
from pathlib import Path

import self_qt
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon
from self_qt import tokens

from ..shared.hotkeys import key_and_ticks
from ..shared.messages import text
from ..shared.speaker import Speaker
from ..shared.tool import Button, Tool, Workbench
from . import desktop, running
from .settings import Choice, list_free_keys, read_choices, save_choices
from .tools import TOOLS
from .window import Actions, build_window

_POLL_MS = 200
_STOP_SECONDS = 3


class _Reports(QObject):
    arrived = Signal(object, str, str)


def run_app(output: Path, asked_to_open: int) -> None:
    desktop.use_own_taskbar_icon()
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(desktop.icon_file("icon.ico"))))
    self_qt.install(app)
    speaker = Speaker()
    reports = _Reports()
    settings = output / "settings.json"
    choices = read_choices(settings, TOOLS)
    runs: dict[Tool, running.Run] = {}

    def workbench(tool: Tool) -> Workbench:
        return Workbench(
            key=choices[tool.folder].key,
            output=output / tool.folder,
            show=lambda line: reports.arrived.emit(tool, line, "success"),
            show_failure=lambda line: reports.arrived.emit(tool, line, "danger"),
            play=speaker.play,
            play_and_wait=speaker.play_and_wait,
        )

    def start(tool: Tool) -> None:
        runs[tool] = running.start(tool, workbench(tool), key_and_ticks, runs.get(tool))

    def choose(tool: Tool, choice: Choice) -> None:
        choices[tool.folder] = choice
        save_choices(settings, choices)
        if tool in runs:
            runs[tool].stopping.set()
        if choice.is_on:
            start(tool)
        else:
            show_off(tool)

    def press(tool: Tool, button: Button) -> None:
        running.press(button.press, workbench(tool))

    def show_report(tool: Tool, line: str, tone: str) -> None:
        statuses[tool].show_status(line, tone if choices[tool.folder].is_on or tone == "danger" else "text_muted")

    def show_off(tool: Tool) -> None:
        statuses[tool].show_status(text("app.off"), "text_muted")

    def open_window() -> None:
        window.showNormal()
        window.raise_()
        window.activateWindow()

    def quit_app() -> None:
        tray.hide()
        for run in runs.values():
            run.stopping.set()
        for run in runs.values():
            run.thread.join(_STOP_SECONDS)
        app.quit()

    def color_title_bar() -> None:
        colors = self_qt.colors()
        desktop.color_title_bar(int(window.winId()), colors.room, colors == tokens.DARK)

    window, statuses = build_window(
        {tool: choices[tool.folder] for tool in TOOLS},
        Actions(choose=choose, press=press, list_free_keys=lambda tool: list_free_keys(choices, tool)),
    )
    window.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, False)
    window.closed.connect(window.hide)
    reports.arrived.connect(show_report)
    color_title_bar()
    app.styleHints().colorSchemeChanged.connect(lambda _scheme: color_title_bar())

    menu = QMenu()
    menu.addAction(text("app.open"), open_window)
    menu.addAction(text("app.quit"), quit_app)
    tray_icon = "light.png" if desktop.has_light_taskbar() else "dark.png"
    tray = QSystemTrayIcon(QIcon(str(desktop.icon_file(tray_icon))), toolTip=text("app.title"))
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: reason == QSystemTrayIcon.ActivationReason.Trigger and open_window())
    tray.show()

    for tool in TOOLS:
        start(tool) if choices[tool.folder].is_on else show_off(tool)
    poll = QTimer(interval=_POLL_MS)
    poll.timeout.connect(lambda: desktop.is_signaled(asked_to_open) and open_window())
    poll.start()
    open_window()
    app.exec()
