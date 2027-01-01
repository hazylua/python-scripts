import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ..shared.hotkeys import KEYS
from ..shared.tool import Tool


@dataclass(frozen=True)
class Choice:
    is_on: bool
    key: str


def read_choices(path: Path, tools: tuple[Tool, ...]) -> dict[str, Choice]:
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    return {tool.folder: _to_choice(saved.get(tool.folder), tool) for tool in tools}


def save_choices(path: Path, choices: dict[str, Choice]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({name: asdict(choice) for name, choice in choices.items()}, indent=2), encoding="utf-8")


def list_free_keys(choices: dict[str, Choice], tool: Tool) -> list[str]:
    used = {choice.key for folder, choice in choices.items() if folder != tool.folder}
    return [key for key in KEYS if key not in used]


def _to_choice(saved: dict | None, tool: Tool) -> Choice:
    saved = saved or {}
    key = saved.get("key")
    return Choice(is_on=saved.get("is_on") is not False, key=key if key in KEYS else tool.default_key)
