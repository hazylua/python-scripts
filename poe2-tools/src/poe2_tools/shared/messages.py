import json
from importlib.resources import files

_ENGLISH = json.loads(files("poe2_tools").joinpath("locales/en.json").read_text(encoding="utf-8"))


def text(key: str, /, **values: object) -> str:
    return _ENGLISH[key].format(**values)


def counted(key: str, count: int, /, **values: object) -> str:
    return text(f"{key}.{'one' if count == 1 else 'other'}", count=count, **values)
