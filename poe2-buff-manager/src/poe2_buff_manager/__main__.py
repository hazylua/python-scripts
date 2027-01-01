import argparse
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

from . import session
from .messages import text
from .pictures import Folder

if TYPE_CHECKING:
    from .speaker import Speaker

_KEYS = {f"F{number}": number for number in range(1, 25)}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if sys.platform != "win32":
        return _fail(text("cli.windowsOnly"))
    from . import windows

    from .speaker import Speaker

    speaker = Speaker()
    folder = Folder(args.output)
    try:
        if args.listen:
            session.play_all(folder, speaker.play_and_wait, _show)
        else:
            _watch(_desktop(speaker), session.Watching(folder), args.key)
    except windows.KeyTaken:
        return _fail(text("cli.keyTaken", key=args.key))
    except KeyboardInterrupt:
        pass
    return 0


def _watch(desktop: session.Desktop, watching: session.Watching, key: str) -> None:
    from . import windows

    desktop.show(text("session.ready", key=key))
    for event in windows.key_and_ticks(_KEYS[key]):
        if event == "key":
            session.capture_buff(desktop, watching)
        else:
            session.check_buffs(desktop, watching)


def _desktop(speaker: "Speaker") -> session.Desktop:
    from . import reading, windows

    windows.use_real_pixels()
    return session.Desktop(
        find_game=windows.find_game,
        take_picture=windows.open_camera(),
        cursor=windows.cursor,
        read_lines=reading.load_reader(),
        play=speaker.play,
        clock=time.monotonic,
        show=_show,
    )


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="poe2-buff-manager", description=text("cli.description"))
    parser.add_argument("--key", type=str.upper, choices=_KEYS, default="F6", metavar="KEY", help=text("cli.key"))
    parser.add_argument("--output", type=Path, default=Path("output"), metavar="DIR", help=text("cli.output"))
    parser.add_argument("--listen", action="store_true", help=text("cli.listen"))
    return parser.parse_args(argv)


def _show(line: str) -> None:
    print(line, flush=True)


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
