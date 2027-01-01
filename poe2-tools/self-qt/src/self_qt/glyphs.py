from typing import Literal

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath

from .painting import stroke

Glyph = Literal["close", "folder", "power", "tune"]
_GRID = 24


def draw(painter: QPainter, glyph: Glyph, area: QRectF, color: str) -> None:
    scale = area.width() / _GRID
    pen = stroke(color)
    pen.setWidthF(pen.widthF() / scale)
    painter.save()
    painter.translate(area.topLeft())
    painter.scale(scale, scale)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(_PATHS[glyph]())
    painter.restore()


def _close() -> QPainterPath:
    return _lines([(18, 6), (6, 18)], [(6, 6), (18, 18)])


def _folder() -> QPainterPath:
    return _lines([(2, 19), (2, 4), (9, 4), (12, 7), (22, 7), (22, 19), (2, 19)])


def _power() -> QPainterPath:
    path = _lines([(12, 2), (12, 12)])
    area = QRectF(3, 4, 18, 18)
    path.arcMoveTo(area, 45)
    path.arcTo(area, 45, -270)
    return path


def _tune() -> QPainterPath:
    path = _lines([(9, 18), (9, 5), (21, 3), (21, 16)])
    path.addEllipse(QPointF(6, 18), 3, 3)
    path.addEllipse(QPointF(18, 16), 3, 3)
    return path


def _lines(*lines: list[tuple[float, float]]) -> QPainterPath:
    path = QPainterPath()
    for first, *rest in lines:
        path.moveTo(*first)
        for point in rest:
            path.lineTo(*point)
    return path


_PATHS = {"close": _close, "folder": _folder, "power": _power, "tune": _tune}
