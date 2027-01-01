from collections.abc import Callable
from dataclasses import dataclass, replace

import self_qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QStackedLayout, QVBoxLayout, QWidget
from self_qt import Entries, GlyphButton, Message, NavItem, Select, Text, WidgetWindow, tokens
from self_qt.theme import sans

from ..shared.messages import text
from ..shared.tool import Button, Entry, Tool
from .settings import Choice

_WIDTH, _HEIGHT = 460, 336
_SIDEBAR = 140
_KEY_WIDTH = 84
_MESSAGE_LINES = 2


@dataclass(frozen=True)
class Actions:
    choose: Callable[[Tool, Choice], None]
    press: Callable[[Tool, Button], None]
    list_free_keys: Callable[[Tool], list[str]]


class ToolWindow(WidgetWindow):
    def __init__(self, choices: dict[Tool, Choice], actions: Actions) -> None:
        super().__init__(text("app.title"), "poe2-tools", text("app.hide"), _WIDTH, _HEIGHT, _SIDEBAR)
        pages = QStackedLayout()
        self.sheet.addLayout(pages)
        self._pages: dict[Tool, _Page] = {}
        for tool, choice in choices.items():
            item = NavItem(tool.name)
            page = _Page(tool, choice, actions, item)
            pages.addWidget(page)
            item.clicked.connect(lambda _checked, page=page: pages.setCurrentWidget(page))
            self.sidebar.addWidget(item)
            self._pages[tool] = page
        self.sidebar.itemAt(0).widget().setChecked(True)

    def show_message(self, tool: Tool, line: str) -> None:
        self._pages[tool].show_message(line)

    def show_passing(self, tool: Tool, line: str) -> None:
        self._pages[tool].show_passing(line)

    def end_passing(self, tool: Tool) -> None:
        self._pages[tool].end_passing()

    def show_failure(self, tool: Tool, line: str) -> None:
        self._pages[tool].show_failure(line)

    def show_entries(self, tool: Tool, entries: tuple[Entry, ...]) -> None:
        self._pages[tool].show_entries(entries)


class _Page(QWidget):
    def __init__(self, tool: Tool, choice: Choice, actions: Actions, item: NavItem) -> None:
        super().__init__()
        self._tool = tool
        self._choice = choice
        self._actions = actions
        self._item = item
        self._shown: tuple[Entry, ...] = ()
        self._lasting = ("", "text_muted")
        self._entries = Entries(tool.name, tool.when_empty)
        self._message = Message(_MESSAGE_LINES)
        self._power = GlyphButton("power", "")
        self._power.clicked.connect(self._turn_on_or_off)

        controls = QHBoxLayout()
        controls.setSpacing(2 * tokens.SIZE_SPACE)
        controls.addWidget(self._power)
        controls.addWidget(self._build_key_list())
        controls.addStretch()
        for button in tool.buttons:
            shown = GlyphButton(button.glyph, button.label)
            shown.clicked.connect(lambda _checked, button=button: actions.press(tool, button))
            controls.addWidget(shown)

        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(2 * tokens.SIZE_SPACE)
        column.addWidget(Text(tool.name, sans(tokens.SIZE_TYPE_BODY, QFont.Weight.DemiBold)))
        column.addWidget(self._entries, 1)
        column.addWidget(self._message)
        column.addLayout(controls)
        self._show_power()

    def show_message(self, line: str) -> None:
        self._lasting = (line, "text_muted")
        self.end_passing()
        self._item.show_dot("success" if self._choice.is_on else None)

    def show_passing(self, line: str) -> None:
        self._message.show_message(line)

    def end_passing(self) -> None:
        self._message.show_message(*self._lasting)

    def show_failure(self, line: str) -> None:
        self._lasting = (line, "danger")
        self.end_passing()
        self._item.show_dot("danger")

    def show_entries(self, entries: tuple[Entry, ...]) -> None:
        self._shown = entries
        is_on = self._choice.is_on
        self._entries.show_entries(
            [self_qt.Entry(entry.name, entry.picture, entry.is_on and is_on) for entry in entries]
        )

    def _build_key_list(self) -> Select:
        keys = Select(self._tool.key_label, self._choice.key, _KEY_WIDTH)
        keys.setToolTip(self._tool.key_label)
        keys.about_to_open.connect(lambda: setattr(keys, "options", self._actions.list_free_keys(self._tool)))
        keys.chosen.connect(lambda key: self._choose(replace(self._choice, key=key)))
        return keys

    def _turn_on_or_off(self) -> None:
        self._choose(replace(self._choice, is_on=not self._choice.is_on))

    def _choose(self, choice: Choice) -> None:
        self._choice = choice
        self._show_power()
        self.show_entries(self._shown)
        self._actions.choose(self._tool, choice)

    def _show_power(self) -> None:
        self._power.fill(self._choice.is_on)
        self._power.rename(text("app.turnOff" if self._choice.is_on else "app.turnOn"))
