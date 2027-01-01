import sys
from dataclasses import replace
from pathlib import Path

import self_qt
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from ..shared.hotkeys import key_and_ticks
from ..shared.messages import text
from ..shared.speaker import Speaker
from ..shared.tool import Button, Tool, Workbench
from . import desktop, place, running
from .settings import Choice, list_free_keys, read_choices, save_choices
from .tools import TOOLS
from .window import Actions, ToolWindow

_POLL_MS = 200
_STOP_SECONDS = 3
_PASSING_MS = 2000


class _Reports(QObject):
    message = Signal(object, str)
    passing = Signal(object, str)
    pressed = Signal(object)
    failure = Signal(object, str)
    entries = Signal(object, object)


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
            show=lambda line: reports.message.emit(tool, line),
            show_failure=lambda line: reports.failure.emit(tool, line),
            show_entries=lambda entries: reports.entries.emit(tool, entries),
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
        passing = replace(workbench(tool), show=lambda line: reports.passing.emit(tool, line))
        running.press(button.press, passing, lambda: reports.pressed.emit(tool))

    def show_off(tool: Tool) -> None:
        window.show_message(tool, text("app.off", key=choices[tool.folder].key))

    def hide_window() -> None:
        place.save(saved_place, window)
        window.hide()

    def open_window() -> None:
        window.showNormal()
        window.raise_()
        window.activateWindow()

    def quit_app() -> None:
        tray.hide()
        place.save(saved_place, window)
        for run in runs.values():
            run.stopping.set()
        for run in runs.values():
            run.thread.join(_STOP_SECONDS)
        app.quit()

    window = ToolWindow(
        {tool: choices[tool.folder] for tool in TOOLS},
        Actions(choose=choose, press=press, list_free_keys=lambda tool: list_free_keys(choices, tool)),
    )
    saved_place = output / "window-place"
    place.restore(saved_place, window)
    window.closed.connect(hide_window)
    reports.message.connect(window.show_message)
    reports.passing.connect(window.show_passing)
    reports.pressed.connect(lambda tool: QTimer.singleShot(_PASSING_MS, lambda: window.end_passing(tool)))
    reports.failure.connect(window.show_failure)
    reports.entries.connect(window.show_entries)

    menu = QMenu()
    menu.addAction(text("app.open"), open_window)
    menu.addAction(text("app.quit"), quit_app)
    tray_icon = "light.png" if desktop.has_light_taskbar() else "dark.png"
    tray = QSystemTrayIcon(QIcon(str(desktop.icon_file(tray_icon))), toolTip=text("app.title"))
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: reason == QSystemTrayIcon.ActivationReason.Trigger and open_window())
    tray.show()

    for tool in TOOLS:
        window.show_entries(tool, tool.read_entries(output / tool.folder))
        start(tool) if choices[tool.folder].is_on else show_off(tool)
    poll = QTimer(interval=_POLL_MS)
    poll.timeout.connect(lambda: desktop.is_signaled(asked_to_open) and open_window())
    poll.start()
    open_window()
    app.exec()
