from dataclasses import dataclass


@dataclass(frozen=True)
class Colors:
    bg: str
    surface: str
    surface_2: str
    room: str
    border: str
    border_strong: str
    text: str
    text_muted: str
    accent: str
    accent_contrast: str
    accent_fill: str
    accent_fill_hover: str
    success: str
    danger: str
    brand: str
    brand_haze: str
    brand_scheme_end: str
    brand_tint: str
    shadow_pop: str


LIGHT = Colors(
    bg="#ced8e5",
    surface="#ffffff",
    surface_2="#ebeef4",
    room="#ced8e5",
    border="#c7ccd5",
    border_strong="#826c7a",
    text="#2f1b2b",
    text_muted="#5b4856",
    accent="#2f1b2b",
    accent_contrast="#ffffff",
    accent_fill="#341f2f",
    accent_fill_hover="#4e3648",
    success="#37575e",
    danger="#803d52",
    brand="#685dae",
    brand_haze="#685462",
    brand_scheme_end="#a199d5",
    brand_tint="#b3c3d4",
    shadow_pop="#29000000",
)

DARK = Colors(
    bg="#131016",
    surface="#1e1a21",
    surface_2="#2c282f",
    room="#131016",
    border="#37333a",
    border_strong="#857f88",
    text="#ebe3e6",
    text_muted="#abb1b9",
    accent="#dce3ed",
    accent_contrast="#1a161d",
    accent_fill="#c8d3df",
    accent_fill_hover="#dce6f3",
    success="#aac6cc",
    danger="#e59cb0",
    brand="#aca2ed",
    brand_haze="#a2a6ad",
    brand_scheme_end="#726c9f",
    brand_tint="#2e3d4b",
    shadow_pop="#99000000",
)

SIZE_TYPE_META = 12
SIZE_TYPE_SMALL = 13
SIZE_TYPE_BODY = 14
SIZE_TYPE_PROSE = 16
SIZE_WORDMARK_TITLE = 22
SIZE_SPACE = 4
SIZE_RADIUS_CTL = 4
SIZE_CONTROL_H = 32
SIZE_CONTROL_H_SM = 24
SIZE_ICON_STROKE = 1.25
SIZE_RAIL = 3
DURATION_FAST = 120
SIZE_RADIUS_LAYER = 6
SIZE_RADIUS_CARD = 8
