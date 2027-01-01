import logging
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from queue import Empty, Queue

import pystray
from PIL import Image

from ..shared.hotkeys import key_and_ticks
from ..shared.messages import text
from ..shared.speaker import Speaker
from ..shared.tool import Button, Tool, Workbench
from . import desktop, running
from .colors import DARK, LIGHT
from .settings import Choice, list_free_keys, read_choices, save_choices
from .tools import TOOLS
from .window import Actions, build_window

_POLL_MS = 100
_STOP_SECONDS = 3


def run_app(output: Path, asked_to_open: int) -> None:
    desktop.use_real_pixels()
    desktop.use_own_taskbar_icon()
    speaker = Speaker()
    later: Queue[Callable[[], None]] = Queue()
    settings = output / "settings.json"
    choices = read_choices(settings, TOOLS)
    runs: dict[Tool, running.Run] = {}
    statuses: dict[Tool, tk.StringVar] = {}

    root = tk.Tk()
    root.withdraw()
    root.report_callback_exception = lambda *error: logging.error("The window failed", exc_info=error)

    def workbench(tool: Tool) -> Workbench:
        return Workbench(
            key=choices[tool.folder].key,
            output=output / tool.folder,
            show=lambda line: later.put(lambda: statuses[tool].set(line)),
            play=speaker.play,
            play_and_wait=speaker.play_and_wait,
        )

    def start(tool: Tool) -> None:
        runs[tool] = running.start(tool, workbench(tool), key_and_ticks, runs.get(tool))

    def choose(tool: Tool, choice: Choice) -> None:
        choices[tool.folder] = choice
        save_choices(settings, choices)
        if tool in runs:
            statuses[tool].set("")
            runs[tool].stopping.set()
        if choice.is_on:
            start(tool)

    def list_keys(tool: Tool) -> list[str]:
        return list_free_keys(choices, tool)

    def press(tool: Tool, button: Button) -> None:
        running.press(button.press, workbench(tool))

    def open_window() -> None:
        root.deiconify()
        root.lift()
        root.focus_force()

    def quit_app() -> None:
        for run in runs.values():
            run.stopping.set()
        for run in runs.values():
            run.thread.join(_STOP_SECONDS)
        tray.stop()
        root.destroy()

    def poll() -> None:
        root.after(_POLL_MS, poll)
        if desktop.is_signaled(asked_to_open):
            open_window()
        try:
            while True:
                later.get_nowait()()
        except Empty:
            pass

    is_light = desktop.has_light_apps()
    statuses.update(
        build_window(
            root,
            LIGHT if is_light else DARK,
            {tool: choices[tool.folder] for tool in TOOLS},
            Actions(choose=choose, press=press, list_free_keys=list_keys, hide=root.withdraw),
        )
    )
    root.iconbitmap(default=str(desktop.icon_file("icon.ico")))
    root.update_idletasks()
    if not is_light:
        desktop.darken_title_bar(root.winfo_id())
    tray = pystray.Icon(
        "poe2-tools",
        Image.open(desktop.icon_file("light.png" if desktop.has_light_taskbar() else "dark.png")),
        text("app.title"),
        pystray.Menu(
            pystray.MenuItem(text("app.open"), lambda: later.put(open_window), default=True),
            pystray.MenuItem(text("app.quit"), lambda: later.put(quit_app)),
        ),
    )
    tray.run_detached()
    for tool in TOOLS:
        if choices[tool.folder].is_on:
            start(tool)
    open_window()
    root.after(_POLL_MS, poll)
    root.mainloop()
