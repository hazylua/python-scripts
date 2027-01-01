from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Event = Literal["key", "tick"]


@dataclass(frozen=True)
class Workbench:
    key: str
    output: Path
    show: Callable[[str], None]
    show_failure: Callable[[str], None]
    play: Callable[[bytes], None]
    play_and_wait: Callable[[bytes], None]


@dataclass(frozen=True)
class Button:
    label: str
    press: Callable[[Workbench], None]


@dataclass(frozen=True)
class Tool:
    folder: str
    name: str
    key_label: str
    default_key: str
    tick_ms: int
    run: Callable[[Workbench, Iterator[Event]], None]
    buttons: tuple[Button, ...] = ()
