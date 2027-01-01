from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import listing, sounds
from .items import Item, parse_item
from ..shared.messages import counted, text
from ..shared.tool import Entry


@dataclass(frozen=True)
class Desktop:
    clipboard_version: Callable[[], int]
    read_clipboard: Callable[[], str]
    write_clipboard: Callable[[str], None]
    play: Callable[[tuple[sounds.Note, ...]], None]
    now: Callable[[], datetime]
    show: Callable[[str], None]
    show_entries: Callable[[tuple[Entry, ...]], None]


@dataclass
class Collecting:
    path: Path
    key: str
    seen_version: int
    items: list[Item] = field(default_factory=list)


def start(desktop: Desktop, output: Path, key: str) -> Collecting:
    path = output / f"{desktop.now():%Y-%m-%d %H-%M-%S}.md"
    collecting = Collecting(path, key, desktop.clipboard_version())
    desktop.play(sounds.STARTED)
    desktop.show(text("grabber.session.started", key=key))
    desktop.show_entries(())
    return collecting


def collect_copied(desktop: Desktop, collecting: Collecting) -> None:
    version = desktop.clipboard_version()
    if version == collecting.seen_version:
        return
    try:
        copied = desktop.read_clipboard()
    except BlockingIOError:
        return
    collecting.seen_version = version
    item = parse_item(copied)
    if item is None:
        return
    desktop.play(sounds.COPIED)
    if item in collecting.items:
        desktop.show(text("grabber.session.repeated", title=item.title))
        return
    collecting.items.append(item)
    _save(collecting)
    desktop.show(text("grabber.session.started", key=collecting.key))
    desktop.show_entries(tuple(Entry(item.title) for item in collecting.items))


def finish(desktop: Desktop, collecting: Collecting) -> None:
    collect_copied(desktop, collecting)
    desktop.play(sounds.STOPPED)
    if not collecting.items:
        desktop.show(text("grabber.session.empty"))
        return
    try:
        desktop.write_clipboard(listing.render_list(tuple(collecting.items)))
    except BlockingIOError:
        desktop.show(text("grabber.session.clipboardBusy"))
        return
    desktop.show(counted("grabber.session.finished", len(collecting.items)))


def _save(collecting: Collecting) -> None:
    collecting.path.parent.mkdir(parents=True, exist_ok=True)
    collecting.path.write_text(listing.render_list(tuple(collecting.items)), encoding="utf-8")
