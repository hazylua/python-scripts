from importlib.resources import files

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication, QToolTip

from . import tokens

_SANS = "IBM Plex Sans"


def install(app: QApplication) -> None:
    app.setStyle("Fusion")
    for weight in ("Regular", "Medium", "SemiBold"):
        font = files("self_qt").joinpath("fonts", "ibm-plex-sans", f"IBMPlexSans-{weight}.ttf")
        QFontDatabase.addApplicationFontFromData(font.read_bytes())
    app.setFont(sans(tokens.SIZE_TYPE_BODY))
    QToolTip.setFont(sans(tokens.SIZE_TYPE_META))
    app.setPalette(_palette())
    app.styleHints().colorSchemeChanged.connect(lambda _scheme: app.setPalette(_palette()))


def colors() -> tokens.Colors:
    return tokens.DARK if is_dark() else tokens.LIGHT


def is_dark() -> bool:
    return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark


def sans(size: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont(_SANS)
    font.setPixelSize(size)
    font.setWeight(weight)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return font


def _palette() -> QPalette:
    shown = colors()
    palette = QPalette()
    for role, color in {
        QPalette.ColorRole.Window: shown.surface,
        QPalette.ColorRole.Base: shown.surface,
        QPalette.ColorRole.Button: shown.surface,
        QPalette.ColorRole.WindowText: shown.text,
        QPalette.ColorRole.Text: shown.text,
        QPalette.ColorRole.ButtonText: shown.text,
        QPalette.ColorRole.ToolTipBase: shown.room,
        QPalette.ColorRole.ToolTipText: shown.text,
        QPalette.ColorRole.Highlight: shown.accent_fill,
        QPalette.ColorRole.HighlightedText: shown.accent_contrast,
    }.items():
        palette.setColor(role, QColor(color))
    return palette
