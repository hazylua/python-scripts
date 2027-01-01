import argparse
import logging
import sys
from pathlib import Path

from ..shared.messages import text


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if sys.platform != "win32":
        print(text("app.windowsOnly"), file=sys.stderr)
        return 1
    from . import desktop, session

    asked_to_open = desktop.open_or_signal_running()
    if asked_to_open is None:
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=args.output / "errors.log", level=logging.ERROR, format="%(asctime)s %(message)s", encoding="utf-8"
    )
    session.run_app(args.output, asked_to_open)
    return 0


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="poe2-tools", description=text("app.description"))
    parser.add_argument("--output", type=Path, default=Path("output"), metavar="DIR", help=text("app.output"))
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main())
