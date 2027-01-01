import argparse
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from . import session, sounds
from .messages import text

_KEYS = {f"F{number}": number for number in range(1, 25)}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if sys.platform != "win32":
        return _fail(text("cli.windowsOnly"))
    from . import windows

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        try:
            _run(_desktop(Path(folder)), args.key, args.output)
        except windows.KeyTaken:
            return _fail(text("cli.keyTaken", key=args.key))
        except KeyboardInterrupt:
            pass
    return 0


def _run(desktop: session.Desktop, key: str, output: Path) -> None:
    from . import windows

    collecting = None
    desktop.show(text("session.ready", key=key))
    for event in windows.key_and_ticks(_KEYS[key]):
        if event == "tick":
            if collecting:
                session.collect_copied(desktop, collecting)
        elif collecting:
            session.finish(desktop, collecting)
            collecting = None
        else:
            collecting = session.start(desktop, output, key)


def _desktop(sound_folder: Path) -> session.Desktop:
    from . import windows

    wavs = {}
    for name, notes in {"started": sounds.STARTED, "stopped": sounds.STOPPED, "copied": sounds.COPIED}.items():
        wavs[notes] = sound_folder / f"{name}.wav"
        wavs[notes].write_bytes(sounds.render_wav(notes))
    return session.Desktop(
        clipboard_version=windows.clipboard_version,
        read_clipboard=windows.read_clipboard,
        write_clipboard=windows.write_clipboard,
        play=lambda notes: windows.play(wavs[notes]),
        now=datetime.now,
        show=lambda line: print(line, flush=True),
    )


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="poe2-grabber", description=text("cli.description"))
    parser.add_argument("--key", type=str.upper, choices=_KEYS, default="F7", metavar="KEY", help=text("cli.key"))
    parser.add_argument("--output", type=Path, default=Path("output"), metavar="DIR", help=text("cli.output"))
    return parser.parse_args(argv)


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
