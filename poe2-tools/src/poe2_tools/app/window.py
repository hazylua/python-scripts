from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout
from self_qt import Button, Select, StatusLine, Switch, Text, TopBar, Window, add_section, tokens
from self_qt.theme import sans

from ..shared.messages import text
from ..shared.tool import Button as ToolButton
from ..shared.tool import Tool
from .settings import Choice

_WIDTH = 520
_KEY_WIDTH = 96


@dataclass(frozen=True)
class Actions:
    choose: Callable[[Tool, Choice], None]
    press: Callable[[Tool, ToolButton], None]
    list_free_keys: Callable[[Tool], list[str]]


def build_window(choices: dict[Tool, Choice], actions: Actions) -> tuple[Window, dict[Tool, StatusLine]]:
    window = Window(text("app.title"), _WIDTH)
    window.column.addWidget(TopBar("poe2-tools"))
    return window, {tool: _add_tool(window, tool, choice, actions) for tool, choice in choices.items()}


def _add_tool(window: Window, tool: Tool, choice: Choice, actions: Actions) -> StatusLine:
    switch = Switch(tool.name, choice.is_on)
    body = add_section(window, tool.name, [switch])
    status = StatusLine()
    body.addWidget(status)

    field = QVBoxLayout()
    field.setSpacing(2 * tokens.SIZE_SPACE)
    field.addWidget(Text(tool.key_label, sans(tokens.SIZE_TYPE_SMALL, QFont.Weight.Medium)))
    controls = QHBoxLayout()
    controls.setSpacing(2 * tokens.SIZE_SPACE)
    keys = Select(tool.key_label, choice.key, _KEY_WIDTH)
    keys.about_to_open.connect(lambda: setattr(keys, "options", actions.list_free_keys(tool)))
    controls.addWidget(keys)
    controls.addStretch()
    for button in tool.buttons:
        shown = Button(button.label)
        shown.clicked.connect(lambda _checked, button=button: actions.press(tool, button))
        controls.addWidget(shown)
    field.addLayout(controls)
    body.addLayout(field)

    def choose(_changed: object) -> None:
        actions.choose(tool, Choice(switch.isChecked(), keys.value))

    switch.toggled.connect(choose)
    keys.chosen.connect(choose)
    return status
