import pytest

from poe2_tools.app.settings import Choice, list_free_keys, read_choices, save_choices
from poe2_tools.app.tools import TOOLS

DEFAULTS = {"item-grabber": Choice(True, "F7"), "buff-manager": Choice(True, "F6")}


def test_remembers_choices(tmp_path):
    choices = DEFAULTS | {"buff-manager": Choice(False, "F9")}
    save_choices(tmp_path / "output" / "settings.json", choices)
    assert read_choices(tmp_path / "output" / "settings.json", TOOLS) == choices


@pytest.mark.parametrize("saved", [None, "", "{", "{}", '{"item-grabber": {"key": "Q"}, "removed-tool": {"key": "F1"}}'])
def test_starts_with_the_defaults_when_nothing_usable_is_saved(tmp_path, saved):
    path = tmp_path / "settings.json"
    if saved is not None:
        path.write_text(saved, encoding="utf-8")
    assert read_choices(path, TOOLS) == DEFAULTS


def test_every_tool_has_its_own_folder_and_key():
    assert len({tool.folder for tool in TOOLS}) == len(TOOLS)
    assert len({tool.default_key for tool in TOOLS}) == len(TOOLS)


def test_offers_every_key_the_other_tools_do_not_use():
    grabber = TOOLS[0]
    keys = list_free_keys(DEFAULTS, grabber)
    assert "F7" in keys
    assert "F6" not in keys
    assert len(keys) == 23
