from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from . import theme, tokens, wordmark
from .controls import GlyphButton
from .painting import smooth

_HEAD = 40
_SIDEBAR_PADDING = 2 * tokens.SIZE_SPACE
_PADDING = 3 * tokens.SIZE_SPACE


class WidgetWindow(QWidget):
    closed = Signal()

    def __init__(self, title: str, name: str, close: str, width: int, height: int, sidebar: int) -> None:
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.setFixedSize(width, height)
        self._sidebar_width = sidebar
        head = QHBoxLayout()
        head.setContentsMargins(_PADDING, 0, _PADDING, 0)
        head.addWidget(Wordmark(name))
        head.addStretch()
        close_button = GlyphButton("close", close, tokens.SIZE_CONTROL_H_SM)
        close_button.clicked.connect(self.close)
        head.addWidget(close_button)
        self.sidebar = QVBoxLayout()
        self.sidebar.setContentsMargins(*[_SIDEBAR_PADDING] * 4)
        self.sidebar.setSpacing(tokens.SIZE_SPACE // 2)
        self.sidebar.setAlignment(Qt.AlignmentFlag.AlignTop)
        side = QWidget()
        side.setFixedWidth(sidebar)
        side.setLayout(self.sidebar)
        self.sheet = QVBoxLayout()
        self.sheet.setContentsMargins(*[_PADDING] * 4)
        below = QHBoxLayout()
        below.setSpacing(0)
        below.addWidget(side)
        below.addLayout(self.sheet, 1)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        bar = QWidget()
        bar.setFixedHeight(_HEAD)
        bar.setLayout(head)
        column.addWidget(bar)
        column.addLayout(below, 1)
        self._ring = _FocusRing(self)
        QApplication.instance().focusChanged.connect(self._ring.follow)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()

    def closeEvent(self, event) -> None:
        event.ignore()
        self.closed.emit()

    def resizeEvent(self, event) -> None:
        self._ring.follow()
        super().resizeEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = smooth(self)
        card = QPainterPath()
        radius = tokens.SIZE_RADIUS_CARD
        card.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        painter.fillPath(card, QColor(colors.room))
        sheet = QPainterPath()
        left = self._sidebar_width
        sheet.addRect(QRectF(left, _HEAD, self.width() - left, self.height() - _HEAD))
        painter.fillPath(card.intersected(sheet), QColor(colors.surface))
        painter.fillRect(0, _HEAD - 1, self.width(), 1, QColor(colors.border))
        painter.fillRect(left - 1, _HEAD, 1, self.height() - _HEAD - 1, QColor(colors.border))
        painter.strokePath(card, QPen(QColor(colors.border), 1))


class _FocusRing(QWidget):
    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def follow(self, *_focus: QWidget | None) -> None:
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        focused = self.parentWidget().focusWidget()
        if focused is None or not focused.hasFocus() or not getattr(focused, "has_keyboard_focus", False):
            return
        area = QRectF(QRect(focused.mapTo(self.parentWidget(), QPoint(0, 0)), focused.size()))
        painter = smooth(self)
        painter.setPen(QPen(QColor(theme.colors().accent), 2))
        around = area.adjusted(-3, -3, 3, 3)
        painter.drawRoundedRect(around, tokens.SIZE_RADIUS_CTL + 2, tokens.SIZE_RADIUS_CTL + 2)


class Wordmark(QWidget):
    def __init__(self, name: str) -> None:
        super().__init__()
        self._name = name
        self._caret_is_shown = False
        self._blink = QTimer(self, interval=550)
        self._blink.timeout.connect(self._toggle_caret)
        size = tokens.SIZE_WORDMARK_TITLE
        width = wordmark.compose(name, theme.colors()).width * size / wordmark.height()
        self.setFixedSize(round(width), size)
        self.setAccessibleName(f"://{name}")

    def enterEvent(self, _event) -> None:
        self._blink.start()
        self._toggle_caret()

    def leaveEvent(self, _event) -> None:
        self._blink.stop()
        self._caret_is_shown = False
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = smooth(self)
        drawing = wordmark.compose(self._name, colors)
        wordmark.draw(painter, drawing, QRectF(self.rect()))
        if self._caret_is_shown:
            wordmark.draw_caret(painter, drawing, QRectF(self.rect()), colors.brand)

    def _toggle_caret(self) -> None:
        self._caret_is_shown = not self._caret_is_shown
        self.update()
