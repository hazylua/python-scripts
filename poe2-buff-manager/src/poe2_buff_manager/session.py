from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import icons, names, pictures, watching
from .messages import text

_BAR_WIDTH, _BAR_HEIGHT = 0.9, 0.25
_GLOBE_WIDTH, _GLOBE_TOP = 0.05, 0.9
_RELOAD_SECONDS = 2
_RETURN_SECONDS = 1.5


@dataclass(frozen=True)
class GameWindow:
    left: int
    top: int
    width: int
    height: int


@dataclass(frozen=True)
class Desktop:
    find_game: Callable[[], GameWindow | None]
    take_picture: Callable[[GameWindow], np.ndarray]
    cursor: Callable[[], tuple[int, int]]
    read_lines: Callable[[np.ndarray], list[names.Line]]
    click: Callable[[], None]
    prepare: Callable[[str], None]
    say: Callable[[str], None]
    clock: Callable[[], float]
    show: Callable[[str], None]


@dataclass
class Buff:
    name: str
    picture: np.ndarray
    presence: watching.Presence = field(default_factory=watching.Presence)
    last: icons.Sighting | None = None


@dataclass
class Watching:
    folder: pictures.Folder
    buffs: dict[Path, Buff] = field(default_factory=dict)
    versions: dict[Path, int] = field(default_factory=dict)
    life_globe: np.ndarray | None = None
    loaded_at: float | None = None
    hidden_at: float | None = None


def capture_buff(desktop: Desktop, watching_now: Watching) -> None:
    game = desktop.find_game()
    if game is None:
        desktop.show(text("capture.notInGame"))
        return
    x, y = desktop.cursor()
    screen = desktop.take_picture(game)
    icon = icons.find_icon(screen, (x - game.left, y - game.top))
    if icon is None:
        desktop.say(text("capture.noIconSpoken"))
        desktop.show(text("capture.noIcon"))
        return
    desktop.click()
    folder = watching_now.folder
    area = names.tooltip_area(icon, game.height)
    section = screen[area.top : area.bottom, area.left : area.right]
    pictures.save_picture(folder.last_capture, section)
    icon_in_section = icons.Box(icon.left - area.left, icon.top, icon.right - area.left, icon.bottom)
    name = names.pick_name(desktop.read_lines(section), icon_in_section, game.height)
    path = folder.buffs / f"{name or _next_unnamed(folder.buffs)}.png"
    pictures.save_picture(path, icons.cut_picture(screen, icon))
    pictures.save_picture(folder.life_globe, _cut_life_globe(screen))
    desktop.say(text("capture.addedSpoken", name=path.stem))
    desktop.show(text("capture.added" if name else "capture.unnamed", name=path.stem, path=path.resolve()))
    reload_buffs(desktop, watching_now)


def check_buffs(desktop: Desktop, watching_now: Watching) -> None:
    now = desktop.clock()
    if watching_now.loaded_at is None or now - watching_now.loaded_at >= _RELOAD_SECONDS:
        reload_buffs(desktop, watching_now)
    if not watching_now.buffs:
        return
    game = desktop.find_game()
    if game is None or not _shows_life_globe(desktop, game, watching_now.life_globe):
        watching_now.hidden_at = now
        return
    just_returned = watching_now.hidden_at is not None and now - watching_now.hidden_at < _RETURN_SECONDS
    bar_size = (round(game.height * _BAR_WIDTH), round(game.height * _BAR_HEIGHT))
    bar = desktop.take_picture(GameWindow(game.left, game.top, min(bar_size[0], game.width), bar_size[1]))
    for buff in watching_now.buffs.values():
        sighting = icons.find_picture(bar, buff.picture, buff.last)
        buff.last = sighting or buff.last
        if just_returned and sighting is None:
            buff.presence = watching.pause(buff.presence)
            continue
        was_on = buff.presence.is_on
        buff.presence = watching.observe(buff.presence, sighting is not None, now)
        if was_on and not buff.presence.is_on:
            desktop.say(text("watch.outSpoken", name=buff.name))
            desktop.show(text("watch.out", name=buff.name))


def reload_buffs(desktop: Desktop, watching_now: Watching) -> None:
    watching_now.loaded_at = desktop.clock()
    versions = pictures.list_versions(watching_now.folder.buffs)
    if versions == watching_now.versions:
        return
    buffs = {}
    for path, version in versions.items():
        if watching_now.versions.get(path) == version and path in watching_now.buffs:
            buffs[path] = watching_now.buffs[path]
            continue
        picture = pictures.read_picture(path)
        if picture is not None:
            buffs[path] = Buff(path.stem, picture)
            desktop.prepare(text("watch.outSpoken", name=path.stem))
    watching_now.buffs, watching_now.versions = buffs, versions
    watching_now.life_globe = pictures.read_picture(watching_now.folder.life_globe)
    if buffs:
        desktop.show(text("watch.list", names=", ".join(buff.name for buff in buffs.values())))


def _shows_life_globe(desktop: Desktop, game: GameWindow, expected: np.ndarray | None) -> bool:
    if expected is None:
        return True
    top = round(game.height * _GLOBE_TOP)
    corner = GameWindow(game.left, game.top + top, round(game.height * _GLOBE_WIDTH), game.height - top)
    return icons.looks_like(desktop.take_picture(corner), expected)


def _cut_life_globe(screen: np.ndarray) -> np.ndarray:
    height = screen.shape[0]
    return screen[round(height * _GLOBE_TOP) :, : round(height * _GLOBE_WIDTH)]


def _next_unnamed(folder: Path) -> str:
    number = 1
    while (folder / f"{text('capture.unnamedBuff', number=number)}.png").exists():
        number += 1
    return text("capture.unnamedBuff", number=number)
