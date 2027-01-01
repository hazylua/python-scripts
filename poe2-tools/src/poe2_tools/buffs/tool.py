import time
from collections.abc import Iterator
from pathlib import Path

from ..shared.folders import open_folder
from ..shared.messages import text
from ..shared.tool import Button, Entry, Event, Tool, Workbench


def _run(workbench: Workbench, events: Iterator[Event]) -> None:
    from . import reading, session, windows
    from .pictures import Folder

    desktop = session.Desktop(
        find_game=windows.find_game,
        take_picture=windows.open_camera(),
        cursor=windows.cursor,
        read_lines=reading.load_reader(),
        play=workbench.play,
        clock=time.monotonic,
        show=workbench.show,
        show_entries=workbench.show_entries,
    )
    watching = session.Watching(Folder(workbench.output))
    desktop.show(text("buffs.session.ready", key=workbench.key))
    for event in events:
        if event == "key":
            session.capture_buff(desktop, watching)
        else:
            session.check_buffs(desktop, watching)


def _play_tunes(workbench: Workbench) -> None:
    from . import session
    from .pictures import Folder

    session.play_all(Folder(workbench.output), workbench.play_and_wait, workbench.show)


def _read_entries(output: Path) -> tuple[Entry, ...]:
    from . import session
    from .pictures import Folder

    return session.read_entries(Folder(output))


BUFF_MANAGER = Tool(
    folder="buff-manager",
    name=text("buffs.name"),
    key_label=text("buffs.key"),
    when_empty=text("buffs.empty"),
    default_key="F6",
    tick_ms=150,
    run=_run,
    buttons=(
        Button(text("buffs.playTunes"), "tune", _play_tunes),
        Button(text("buffs.openBuffs"), "folder", lambda workbench: open_folder(workbench.output / "buffs")),
    ),
    read_entries=_read_entries,
)
