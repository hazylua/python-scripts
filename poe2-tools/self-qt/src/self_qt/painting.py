from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from . import theme, tokens


def smooth(widget: QWidget) -> QPainter:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return painter


def draw_words(painter: QPainter, area: QRect, words: str) -> None:
    """Draws one line as shapes, because Windows gives Qt's own text colored edges and uneven stems.

    Light letters look thin drawn once, so they are drawn twice, which comes to what egui does to them.
    """
    metrics = QFontMetricsF(painter.font())
    baseline = round(area.top() + (area.height() - metrics.height()) / 2 + metrics.ascent())
    letters = QPainterPath()
    letters.addText(QPointF(area.left(), baseline), painter.font(), words)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    for _ in range(2 if theme.is_dark() else 1):
        painter.fillPath(letters, painter.pen().color())
    painter.restore()


def draw_frame(
    painter: QPainter, area: QRect, fill: str | QColor, border: str | QColor, radius: int = tokens.SIZE_RADIUS_CTL
) -> None:
    painter.setPen(QPen(QColor(border), 1))
    painter.setBrush(QColor(fill))
    painter.drawRoundedRect(QRectF(area).adjusted(0.5, 0.5, -0.5, -0.5), radius - 0.5, radius - 0.5)
    painter.setBrush(Qt.BrushStyle.NoBrush)


def stroke(color: str) -> QPen:
    return QPen(
        QColor(color),
        tokens.SIZE_ICON_STROKE,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )


def scroll_style() -> str:
    colors = theme.colors()
    return f"""
        QListWidget {{ background: transparent; outline: 0; }}
        QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; padding: 2px; }}
        QScrollBar::handle:vertical {{ background: {colors.border_strong}; border-radius: 2px; min-height: 24px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    """
