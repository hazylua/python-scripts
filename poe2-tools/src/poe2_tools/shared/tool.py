from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Event = Literal["key", "tick"]


@dataclass(frozen=True)
class Entry:
    name: str
    picture: bytes | None = None
    is_on: bool = False


@dataclass(frozen=True)
class Workbench:
    key: str
    output: Path
    show: Callable[[str], None]
    show_failure: Callable[[str], None]
    show_entries: Callable[[tuple[Entry, ...]], None]
    play: Callable[[bytes], None]
    play_and_wait: Callable[[bytes], None]


@dataclass(frozen=True)
class Button:
    label: str
    glyph: Literal["folder", "tune"]
    press: Callable[[Workbench], None]


@dataclass(frozen=True)
class Tool:
    folder: str
    name: str
    key_label: str
    when_empty: str
    default_key: str
    tick_ms: int
    run: Callable[[Workbench, Iterator[Event]], None]
    buttons: tuple[Button, ...] = ()
    read_entries: Callable[[Path], tuple[Entry, ...]] = lambda _output: ()
