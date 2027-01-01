import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from ..shared.messages import text
from ..shared.tool import Button, Tool
from .colors import Colors
from .settings import Choice

_FONT = "Segoe UI"


@dataclass(frozen=True)
class Actions:
    choose: Callable[[Tool, Choice], None]
    press: Callable[[Tool, Button], None]
    list_free_keys: Callable[[Tool], list[str]]
    hide: Callable[[], None]


@dataclass(frozen=True)
class Look:
    colors: Colors
    scale: float

    def px(self, size: float) -> int:
        return round(size * self.scale)


def build_window(
    root: tk.Tk, colors: Colors, choices: dict[Tool, Choice], actions: Actions
) -> dict[Tool, tk.StringVar]:
    look = Look(colors, root.winfo_fpixels("1i") / 96)
    root.title(text("app.title"))
    root.configure(bg=colors.surface)
    root.resizable(False, False)
    root.protocol("WM_DELETE_WINDOW", actions.hide)
    _style(root, look)
    statuses = {}
    for index, (tool, choice) in enumerate(choices.items()):
        if index:
            tk.Frame(root, bg=colors.border, height=1).pack(fill="x")
        statuses[tool] = _add_tool(root, look, (tool, choice), actions)
    return statuses


def _add_tool(root: tk.Tk, look: Look, chosen: tuple[Tool, Choice], actions: Actions) -> tk.StringVar:
    tool, choice = chosen
    colors, px = look.colors, look.px
    row = tk.Frame(root, bg=colors.surface)
    row.pack(fill="x", padx=px(20), pady=px(16))
    row.columnconfigure(0, weight=1)

    is_on, key, status = tk.BooleanVar(value=choice.is_on), tk.StringVar(value=choice.key), tk.StringVar()

    def choose(_event: object = None) -> None:
        row.focus_set()
        actions.choose(tool, Choice(is_on.get(), key.get()))

    boxes = [ImageTk.PhotoImage(_draw_box(look, ticked), master=root) for ticked in (False, True)]
    switch = tk.Checkbutton(
        row,
        text=tool.name,
        variable=is_on,
        command=choose,
        image=boxes[0],
        selectimage=boxes[1],
        compound="left",
        indicatoron=False,
        font=(_FONT, 12, "bold"),
        bg=colors.surface,
        fg=colors.text,
        activebackground=colors.surface,
        activeforeground=colors.text,
        selectcolor=colors.surface,
        bd=0,
        relief="flat",
        offrelief="flat",
        overrelief="flat",
        highlightthickness=px(1),
        highlightbackground=colors.surface,
        highlightcolor=colors.border_strong,
        cursor="hand2",
    )
    switch.boxes = boxes
    switch.grid(row=0, column=0, sticky="w")

    buttons = tk.Frame(row, bg=colors.surface)
    buttons.grid(row=0, column=1, sticky="e")
    for button in tool.buttons:
        _add_button(buttons, look, button.label, lambda button=button: actions.press(tool, button))

    tk.Label(row, text=tool.key_label, font=(_FONT, 10), bg=colors.surface, fg=colors.text_muted).grid(
        row=1, column=0, sticky="w", pady=(px(12), 0)
    )
    keys = ttk.Combobox(row, textvariable=key, state="readonly", width=5, font=(_FONT, 10))
    keys.configure(postcommand=lambda: keys.configure(values=actions.list_free_keys(tool)))
    keys.bind("<<ComboboxSelected>>", choose)
    keys.grid(row=1, column=1, sticky="e", pady=(px(12), 0))

    tk.Label(
        row,
        textvariable=status,
        font=(_FONT, 10),
        bg=colors.surface,
        fg=colors.text,
        justify="left",
        anchor="nw",
        height=2,
        wraplength=px(420),
    ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(px(12), 0))
    row.columnconfigure(0, minsize=px(240))
    row.columnconfigure(1, minsize=px(180))
    return status


def _add_button(parent: tk.Frame, look: Look, label: str, press: Callable[[], None]) -> None:
    colors, px = look.colors, look.px
    edge = tk.Frame(parent, bg=colors.border_strong, padx=1, pady=1)
    edge.pack(side="left", padx=(px(8), 0))
    tk.Button(
        edge,
        text=label,
        command=press,
        font=(_FONT, 10),
        bg=colors.surface,
        fg=colors.text,
        activebackground=colors.control,
        activeforeground=colors.text,
        bd=0,
        relief="flat",
        highlightthickness=0,
        padx=px(10),
        pady=px(3),
        cursor="hand2",
    ).pack()


def _style(root: tk.Tk, look: Look) -> None:
    colors = look.colors
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "TCombobox",
        foreground=colors.text,
        arrowcolor=colors.text,
        background=colors.surface,
        bordercolor=colors.border_strong,
        lightcolor=colors.surface,
        darkcolor=colors.surface,
        arrowsize=look.px(12),
        padding=look.px(4),
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", colors.surface)],
        selectbackground=[("readonly", colors.surface)],
        selectforeground=[("readonly", colors.text)],
        background=[("active", colors.control)],
        bordercolor=[("focus", colors.text)],
    )
    for option, color in {
        "background": colors.surface,
        "foreground": colors.text,
        "selectBackground": colors.fill,
        "selectForeground": colors.on_fill,
    }.items():
        root.option_add(f"*TCombobox*Listbox.{option}", color)
    root.option_add("*TCombobox*Listbox.font", f"{{{_FONT}}} 10")


def _draw_box(look: Look, is_ticked: bool) -> Image.Image:
    size, sharper = look.px(18), 4
    unit = size * sharper / 18
    gap = look.px(8)
    image = Image.new("RGB", ((size + gap) * sharper, size * sharper), look.colors.surface)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (unit, unit, 17 * unit, 17 * unit),
        radius=3 * unit,
        fill=look.colors.fill if is_ticked else look.colors.surface,
        outline=look.colors.fill if is_ticked else look.colors.border_strong,
        width=round(1.3 * unit),
    )
    if is_ticked:
        tick = [(5 * unit, 9.2 * unit), (7.9 * unit, 12 * unit), (13 * unit, 6.2 * unit)]
        draw.line(tick, fill=look.colors.on_fill, width=round(1.9 * unit), joint="curve")
    return image.resize((size + gap, size), Image.Resampling.LANCZOS)
