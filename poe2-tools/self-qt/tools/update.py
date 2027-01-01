import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
THEME = "plum-and-sky.json"
COLORS = (
    "bg",
    "surface",
    "surface-2",
    "room",
    "border",
    "border-strong",
    "text",
    "text-muted",
    "accent",
    "accent-contrast",
    "accent-fill",
    "accent-fill-hover",
    "success",
    "danger",
    "brand",
    "brand-haze",
    "brand-scheme-end",
    "brand-tint",
    "shadow-pop",
)
NUMBERS = (
    "size-type-meta",
    "size-type-small",
    "size-type-body",
    "size-type-prose",
    "size-wordmark-title",
    "size-space",
    "size-radius-ctl",
    "size-control-h",
    "size-control-h-sm",
    "size-icon-stroke",
    "size-rail",
    "duration-fast",
)
PIXELS = {"px": 1, "rem": 16, "ms": 1}


def main() -> None:
    source = Path(sys.argv[1])
    package = ROOT / "src" / "self_qt"
    (package / "tokens.py").write_text(render(source), encoding="utf-8")
    shutil.copy(source / "brand" / "wordmark.json", package / "wordmark.json")
    shutil.copy(source / "brand" / "LICENSE", ROOT / "wordmark-LICENSE.txt")
    shutil.copy(source / "VERSION", ROOT / "DESIGN_SYSTEM_VERSION")


def render(source: Path) -> str:
    base = read(source / "tokens.json") | read(source / "tokens" / "themes" / THEME)
    lines = ["from dataclasses import dataclass", "", "", "@dataclass(frozen=True)", "class Colors:"]
    lines += [f"    {snake(name)}: str" for name in COLORS]
    for constant, mode in (("LIGHT", "light.json"), ("DARK", "dark.json")):
        tokens = base | read(source / "tokens" / mode)
        lines += ["", "" if constant == "LIGHT" else None, f"{constant} = Colors("]
        lines += [f'    {snake(name)}="{color(tokens, name)}",' for name in COLORS] + [")"]
    compact = base | read(source / "tokens" / "compact.json")
    roomy = base | read(source / "tokens" / "roomy.json")
    lines += ["", *(f"{snake(name).upper()} = {number(compact, name)}" for name in NUMBERS)]
    lines += [f"SIZE_RADIUS_LAYER = {number(compact, 'size-radius-card')}"]
    lines += [f"SIZE_RADIUS_CARD = {number(roomy, 'size-radius-card')}"]
    return "\n".join(line for line in lines if line is not None) + "\n"


def color(tokens: dict, name: str) -> str:
    found = value(tokens, f"color-{name}")
    alpha = round(found.get("alpha", 1) * 255)
    return found["hex"] if alpha == 255 else f"#{alpha:02x}{found['hex'][1:]}"


def number(tokens: dict, name: str) -> float | int:
    found = value(tokens, name)
    if isinstance(found, dict):
        found = found["value"] * PIXELS[found["unit"]]
    return int(found) if found == int(found) else found


def value(tokens: dict, name: str) -> dict | float | str:
    found = tokens[name]["$value"]
    return value(tokens, found[1:-1]) if isinstance(found, str) and found.startswith("{") else found


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def snake(name: str) -> str:
    return name.replace("-", "_")


if __name__ == "__main__":
    main()
