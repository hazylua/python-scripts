import argparse
import sys
import tempfile
import time
from pathlib import Path

from . import session
from .messages import text
from .pictures import Folder

_KEYS = {f"F{number}": number for number in range(1, 25)}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if sys.platform != "win32":
        return _fail(text("cli.windowsOnly"))
    if args.voice_script and not args.voice_script.is_file():
        return _fail(text("cli.noVoiceScript", path=args.voice_script))
    from . import windows

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        try:
            _run(_desktop(args, Path(temporary)), args)
        except windows.KeyTaken:
            return _fail(text("cli.keyTaken", key=args.key))
        except KeyboardInterrupt:
            pass
    return 0


def _run(desktop: session.Desktop, args: argparse.Namespace) -> None:
    from . import windows

    watching = session.Watching(Folder(args.output))
    desktop.show(text("session.ready", key=args.key))
    for event in windows.key_and_ticks(_KEYS[args.key]):
        if event == "key":
            session.capture_buff(desktop, watching)
        else:
            session.check_buffs(desktop, watching)


def _desktop(args: argparse.Namespace, temporary: Path) -> session.Desktop:
    import winsound

    from . import reading, voice, windows

    windows.use_real_pixels()
    speaker = voice.Voice(temporary, Folder(args.output).voices, args.voice_script, _show)
    return session.Desktop(
        find_game=windows.find_game,
        take_picture=windows.open_camera(),
        cursor=windows.cursor,
        read_lines=reading.load_reader(),
        click=lambda: winsound.Beep(1319, 40),
        prepare=speaker.prepare,
        say=speaker.say,
        clock=time.monotonic,
        show=_show,
    )


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="poe2-buff-manager", description=text("cli.description"))
    parser.add_argument("--key", type=str.upper, choices=_KEYS, default="F6", metavar="KEY", help=text("cli.key"))
    parser.add_argument("--output", type=Path, default=Path("output"), metavar="DIR", help=text("cli.output"))
    parser.add_argument("--voice-script", type=Path, metavar="FILE", help=text("cli.voiceScript"))
    return parser.parse_args(argv)


def _show(line: str) -> None:
    print(line, flush=True)


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
