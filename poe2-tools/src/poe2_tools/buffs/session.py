from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import icons, names, pictures, tunes, watching
from ..shared.messages import text
from ..shared.tool import Entry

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
    play: Callable[[bytes], None]
    clock: Callable[[], float]
    show: Callable[[str], None]
    show_entries: Callable[[tuple[Entry, ...]], None]


@dataclass
class Buff:
    name: str
    image: bytes
    picture: np.ndarray
    tune: tunes.Tune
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
        desktop.show(text("buffs.capture.notInGame"))
        return
    x, y = desktop.cursor()
    screen = desktop.take_picture(game)
    icon = icons.find_icon(screen, (x - game.left, y - game.top))
    if icon is None:
        desktop.play(tunes.render_refusal())
        desktop.show(text("buffs.capture.noIcon"))
        return
    desktop.play(tunes.render_tick())
    folder = watching_now.folder
    area = names.tooltip_area(icon, game.height)
    section = screen[area.top : area.bottom, area.left : area.right]
    pictures.save_picture(folder.last_capture, section)
    icon_in_section = icons.Box(icon.left - area.left, icon.top, icon.right - area.left, icon.bottom)
    name = names.pick_name(desktop.read_lines(section), icon_in_section, game.height)
    path = folder.buffs / f"{name or _next_unnamed(folder.buffs)}.png"
    picture = icons.cut_picture(screen, icon)
    _pass_tune_on(watching_now, path, picture)
    pictures.save_picture(path, picture)
    pictures.save_picture(folder.life_globe, _cut_life_globe(screen))
    desktop.show(text("buffs.capture.added" if name else "buffs.capture.unnamed", name=path.stem))
    reload_buffs(desktop, watching_now)
    added = watching_now.buffs[path]
    added.presence = watching.Presence(is_on=True)
    _show_buffs(desktop, watching_now)
    desktop.play(tunes.render_introduction(added.tune))


def check_buffs(desktop: Desktop, watching_now: Watching) -> None:
    now = desktop.clock()
    if watching_now.loaded_at is None or now - watching_now.loaded_at >= _RELOAD_SECONDS:
        reload_buffs(desktop, watching_now)
    if watching_now.hidden_at is None:
        watching_now.hidden_at = now
    if not watching_now.buffs:
        return
    game = desktop.find_game()
    if game is None or not _shows_life_globe(desktop, game, watching_now.life_globe):
        watching_now.hidden_at = now
        return
    just_returned = now - watching_now.hidden_at < _RETURN_SECONDS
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
        if was_on is None or was_on == buff.presence.is_on:
            continue
        if buff.presence.is_on:
            desktop.play(tunes.render_start(buff.tune))
            desktop.show(text("buffs.watch.started", name=buff.name))
        else:
            desktop.play(tunes.render_end(buff.tune))
            desktop.show(text("buffs.watch.out", name=buff.name))
    _show_buffs(desktop, watching_now)


def reload_buffs(desktop: Desktop, watching_now: Watching) -> None:
    watching_now.loaded_at = desktop.clock()
    versions = pictures.list_versions(watching_now.folder.buffs)
    if versions == watching_now.versions:
        return
    numbers = pictures.read_tunes(watching_now.folder.tunes)
    buffs, used = {}, {}
    for path, version in versions.items():
        picture, image = pictures.read_picture(path), pictures.read_image(path)
        if picture is None or image is None:
            continue
        key = pictures.fingerprint(picture)
        used[key] = numbers[key] if key in numbers else tunes.pick_free([*numbers.values(), *used.values()])
        known = watching_now.buffs.get(path) if watching_now.versions.get(path) == version else None
        buffs[path] = known or Buff(path.stem, image, picture, tunes.TUNES[used[key]])
    pictures.save_tunes(watching_now.folder.tunes, used)
    watching_now.buffs, watching_now.versions = buffs, versions
    watching_now.life_globe = pictures.read_picture(watching_now.folder.life_globe)
    _show_buffs(desktop, watching_now)


def read_entries(folder: pictures.Folder) -> tuple[Entry, ...]:
    images = {path.stem: pictures.read_image(path) for path in pictures.list_versions(folder.buffs)}
    return tuple(Entry(name, image) for name, image in images.items() if image)


def play_all(folder: pictures.Folder, play: Callable[[bytes], None], show: Callable[[str], None]) -> None:
    numbers = pictures.read_tunes(folder.tunes)
    found = False
    for path in pictures.list_versions(folder.buffs):
        picture = pictures.read_picture(path)
        number = numbers.get(pictures.fingerprint(picture)) if picture is not None else None
        if number is not None:
            found = True
            show(text("buffs.watch.playing", name=path.stem))
            play(tunes.render_introduction(tunes.TUNES[number]))
    if not found:
        show(text("buffs.watch.none"))


def _show_buffs(desktop: Desktop, watching_now: Watching) -> None:
    buffs = watching_now.buffs.values()
    desktop.show_entries(tuple(Entry(buff.name, buff.image, buff.presence.is_on is True) for buff in buffs))


def _pass_tune_on(watching_now: Watching, path: Path, picture: np.ndarray) -> None:
    replaced = pictures.read_picture(path)
    numbers = pictures.read_tunes(watching_now.folder.tunes)
    number = numbers.pop(pictures.fingerprint(replaced), None) if replaced is not None else None
    if number is not None:
        pictures.save_tunes(watching_now.folder.tunes, {**numbers, pictures.fingerprint(picture): number})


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
    while (folder / f"{text('buffs.capture.unnamedBuff', number=number)}.png").exists():
        number += 1
    return text("buffs.capture.unnamedBuff", number=number)
