from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainterPath, QPaintEvent
from PySide6.QtWidgets import QAbstractButton

from . import glyphs, theme, tokens
from .glyphs import Glyph
from .painting import smooth

_KEYBOARD = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason)
_GLYPH = 16


class Control(QAbstractButton):
    def __init__(self) -> None:
        super().__init__()
        self.has_keyboard_focus = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def focusInEvent(self, event) -> None:
        self.has_keyboard_focus = event.reason() in _KEYBOARD
        super().focusInEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        else:
            super().keyPressEvent(event)


class GlyphButton(Control):
    def __init__(self, glyph: Glyph, name: str, size: int = tokens.SIZE_CONTROL_H) -> None:
        super().__init__()
        self._glyph = glyph
        self._is_filled = False
        self.setFixedSize(size, size)
        self.rename(name)

    def rename(self, name: str) -> None:
        self.setAccessibleName(name)
        self.setToolTip(name)

    def fill(self, is_filled: bool) -> None:
        self._is_filled = is_filled
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        is_hovered = self.underMouse()
        if self._is_filled:
            fill, color = colors.accent_fill_hover if is_hovered else colors.accent_fill, colors.accent_contrast
        else:
            fill, color = colors.surface_2 if is_hovered else None, colors.text if is_hovered else colors.text_muted
        painter = smooth(self)
        if fill:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(fill))
            painter.drawRoundedRect(self.rect(), tokens.SIZE_RADIUS_CTL, tokens.SIZE_RADIUS_CTL)
        corner = (self.width() - _GLYPH) / 2
        glyphs.draw(painter, self._glyph, QRectF(corner, corner, _GLYPH, _GLYPH), color)


class NavItem(Control):
    def __init__(self, name: str) -> None:
        super().__init__()
        self._dot: str | None = None
        self.setText(name)
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setFont(theme.sans(tokens.SIZE_TYPE_BODY, QFont.Weight.Medium))
        self.setFixedHeight(tokens.SIZE_CONTROL_H)

    def show_dot(self, color: str | None) -> None:
        self._dot = color
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(self.fontMetrics().horizontalAdvance(self.text()), self.height())

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = smooth(self)
        painter.setPen(Qt.PenStyle.NoPen)
        if self.isChecked() or self.underMouse():
            painter.fillPath(self._shape(), QColor(colors.brand_tint if self.isChecked() else colors.surface_2))
        if self.isChecked():
            painter.fillRect(0, 0, tokens.SIZE_RAIL, self.height(), QColor(colors.brand))
        if self._dot:
            painter.setBrush(QColor(getattr(colors, self._dot)))
            painter.drawEllipse(QPointF(self.width() - 12, self.height() / 2), 3, 3)
        painter.setPen(QColor(colors.text if self.isChecked() or self.underMouse() else colors.text_muted))
        left = tokens.SIZE_RAIL + 2 * tokens.SIZE_SPACE
        painter.drawText(self.rect().adjusted(left, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, self.text())

    def _shape(self) -> QPainterPath:
        rounded, square = QPainterPath(), QPainterPath()
        rounded.addRoundedRect(self.rect(), tokens.SIZE_RADIUS_CTL, tokens.SIZE_RADIUS_CTL)
        square.addRect(0, 0, self.width() / 2, self.height())
        return rounded.united(square)
