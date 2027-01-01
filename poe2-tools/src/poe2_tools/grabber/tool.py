from collections.abc import Iterator
from datetime import datetime
from functools import cache

from ..shared.folders import open_folder
from ..shared.messages import text
from ..shared.tool import Button, Event, Tool, Workbench
from . import session, sounds


def _run(workbench: Workbench, events: Iterator[Event]) -> None:
    collect(_desktop(workbench), workbench, events)


def collect(desktop: session.Desktop, workbench: Workbench, events: Iterator[Event]) -> None:
    collecting = None
    desktop.show(text("grabber.session.ready", key=workbench.key))
    for event in events:
        if event == "tick":
            if collecting:
                session.collect_copied(desktop, collecting)
        elif collecting:
            session.finish(desktop, collecting)
            collecting = None
        else:
            collecting = session.start(desktop, workbench.output, workbench.key)
    if collecting:
        session.finish(desktop, collecting)


def _desktop(workbench: Workbench) -> session.Desktop:
    from . import windows

    return session.Desktop(
        clipboard_version=windows.clipboard_version,
        read_clipboard=windows.read_clipboard,
        write_clipboard=windows.write_clipboard,
        play=lambda notes: workbench.play(_render(notes)),
        now=datetime.now,
        show=workbench.show,
        show_entries=workbench.show_entries,
    )


_render = cache(sounds.render_wav)

GRABBER = Tool(
    folder="item-grabber",
    name=text("grabber.name"),
    key_label=text("grabber.key"),
    when_empty=text("grabber.empty"),
    default_key="F7",
    tick_ms=50,
    run=_run,
    buttons=(Button(text("grabber.openLists"), "folder", lambda workbench: open_folder(workbench.output)),),
)
