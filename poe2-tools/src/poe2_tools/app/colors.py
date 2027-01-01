from dataclasses import dataclass


@dataclass(frozen=True)
class Colors:
    surface: str
    control: str
    border: str
    border_strong: str
    text: str
    text_muted: str
    fill: str
    on_fill: str


LIGHT = Colors("#ffffff", "#ebeef4", "#c7ccd5", "#826c7a", "#2f1b2b", "#5b4856", "#341f2f", "#ffffff")
DARK = Colors("#1e1a21", "#2c282f", "#37333a", "#857f88", "#ebe3e6", "#abb1b9", "#c8d3df", "#1a161d")
