from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import listing, sounds
from .items import Item, parse_item
from .messages import counted, text


@dataclass(frozen=True)
class Desktop:
    clipboard_version: Callable[[], int]
    read_clipboard: Callable[[], str]
    write_clipboard: Callable[[str], None]
    play: Callable[[tuple[sounds.Note, ...]], None]
    now: Callable[[], datetime]
    show: Callable[[str], None]


@dataclass
class Collecting:
    path: Path
    seen_version: int
    items: list[Item] = field(default_factory=list)


def start(desktop: Desktop, output: Path, key: str) -> Collecting:
    path = output / f"{desktop.now():%Y-%m-%d %H-%M-%S}.md"
    collecting = Collecting(path, desktop.clipboard_version())
    desktop.play(sounds.STARTED)
    desktop.show(text("session.started", key=key))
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
        desktop.show(text("session.repeated", title=item.title))
        return
    collecting.items.append(item)
    _save(collecting)
    desktop.show(text("session.added", number=len(collecting.items), title=item.title))


def finish(desktop: Desktop, collecting: Collecting) -> None:
    collect_copied(desktop, collecting)
    desktop.play(sounds.STOPPED)
    if not collecting.items:
        desktop.show(text("session.empty"))
        return
    path = collecting.path.resolve()
    try:
        desktop.write_clipboard(listing.render_list(tuple(collecting.items)))
    except BlockingIOError:
        desktop.show(text("session.clipboardBusy", path=path))
        return
    desktop.show(counted("session.finished", len(collecting.items), path=path))


def _save(collecting: Collecting) -> None:
    collecting.path.parent.mkdir(parents=True, exist_ok=True)
    collecting.path.write_text(listing.render_list(tuple(collecting.items)), encoding="utf-8")
