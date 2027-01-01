from collections.abc import Sequence

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QStyledItemDelegate,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from . import theme, tokens, wordmark

SPACE = tokens.SIZE_SPACE
_INSET = 4 * SPACE
_KEYBOARD = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason)


class Window(QWidget):
    closed = Signal()

    def __init__(self, title: str, width: int) -> None:
        super().__init__()
        self.setWindowTitle(title)
        self._width = width
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.column.setSpacing(0)
        self.column.setSizeConstraint(QVBoxLayout.SizeConstraint.SetNoConstraint)
        self._ring = _FocusRing(self)
        QApplication.instance().focusChanged.connect(self._ring.follow)

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        if event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Polish):
            wraps = self.column.hasHeightForWidth()
            height = self.column.totalHeightForWidth(self._width) if wraps else self.column.totalSizeHint().height()
            self.setFixedSize(self._width, height)
        return handled

    def closeEvent(self, event) -> None:
        event.ignore()
        self.closed.emit()

    def resizeEvent(self, event) -> None:
        self._ring.follow()
        super().resizeEvent(event)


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
        area = QRectF(QRect(focused.mapTo(self.parentWidget(), QPointF(0, 0).toPoint()), focused.size()))
        painter = _smooth(self)
        painter.setPen(QPen(QColor(theme.colors().accent), 2))
        around = area.adjusted(-3, -3, 3, 3)
        painter.drawRoundedRect(around, tokens.SIZE_RADIUS_CTL + 2, tokens.SIZE_RADIUS_CTL + 2)


class Text(QLabel):
    def __init__(self, text: str, font: QFont, color: str = "text") -> None:
        super().__init__(text)
        self._color = color
        self.setFont(font)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self._apply_color()

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ApplicationPaletteChange:
            self._apply_color()
        super().changeEvent(event)

    def _apply_color(self) -> None:
        palette = self.palette()
        palette.setColor(self.foregroundRole(), QColor(getattr(theme.colors(), self._color)))
        self.setPalette(palette)


class TopBar(QWidget):
    def __init__(self, tool: str) -> None:
        super().__init__()
        self._tool = tool
        self._caret_is_shown = False
        self._blink = QTimer(self, interval=550)
        self._blink.timeout.connect(self._toggle_caret)
        self.setFixedHeight(52)
        self.setAccessibleName(f"://{tool}")
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event) -> None:
        if not self._area().contains(event.position()):
            self.leaveEvent(event)
        elif not self._blink.isActive():
            self._blink.start()
            self._toggle_caret()

    def leaveEvent(self, _event) -> None:
        self._blink.stop()
        self._caret_is_shown = False
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = _smooth(self)
        painter.fillRect(self.rect(), QColor(colors.room))
        painter.fillRect(0, self.height() - 1, self.width(), 1, QColor(colors.border))
        drawing = wordmark.compose(self._tool, colors)
        wordmark.draw(painter, drawing, self._area())
        if self._caret_is_shown:
            wordmark.draw_caret(painter, drawing, self._area(), colors.brand)

    def _toggle_caret(self) -> None:
        self._caret_is_shown = not self._caret_is_shown
        self.update()

    def _area(self) -> QRectF:
        size = tokens.SIZE_WORDMARK_TITLE
        width = wordmark.compose(self._tool, theme.colors()).width * size / wordmark.height()
        return QRectF(_INSET, (self.height() - 1 - size) / 2, width, size)


def add_section(window: Window, title: str, actions: Sequence[QWidget] = ()) -> QVBoxLayout:
    if window.column.count() > 1:
        window.column.addWidget(_Hairline())
    section = QVBoxLayout()
    section.setContentsMargins(_INSET, 0, _INSET, 6 * SPACE)
    section.setSpacing(0)
    head = QHBoxLayout()
    head.setContentsMargins(0, 6 * SPACE, 0, 3 * SPACE)
    head.setSpacing(2 * SPACE)
    head.addWidget(Text(title, theme.sans(tokens.SIZE_TYPE_PROSE, QFont.Weight.DemiBold)), 1)
    for action in actions:
        head.addWidget(action)
    body = QVBoxLayout()
    body.setSpacing(4 * SPACE)
    section.addLayout(head)
    section.addLayout(body)
    window.column.addLayout(section)
    return body


class _Hairline(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(1)

    def paintEvent(self, _event: QPaintEvent) -> None:
        QPainter(self).fillRect(self.rect(), QColor(theme.colors().border))


class StatusLine(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._tone = "text_muted"
        self._words = Text("", theme.sans(tokens.SIZE_TYPE_BODY))
        self._words.setWordWrap(True)
        self._words.setMinimumHeight(QFontMetrics(self._words.font()).height())
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 0, 0, 0)
        row.addWidget(self._words)

    def show_status(self, words: str, tone: str) -> None:
        self._tone = tone
        self._words.setText(words)
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = _smooth(self)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(getattr(theme.colors(), self._tone)))
        middle = QFontMetrics(self._words.font()).height() / 2
        painter.drawEllipse(QPointF(4, middle), 4, 4)


class _Control(QAbstractButton):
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


class Button(_Control):
    def __init__(self, label: str) -> None:
        super().__init__()
        self.setText(label)
        self.setFont(theme.sans(tokens.SIZE_TYPE_BODY, QFont.Weight.Medium))
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 26, tokens.SIZE_CONTROL_H)

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        is_strong = self.underMouse() or self.hasFocus() and self.has_keyboard_focus
        painter = _smooth(self)
        _draw_frame(painter, self.rect(), colors.surface, colors.border_strong if is_strong else colors.border)
        painter.setPen(QColor(colors.text))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())


class Switch(_Control):
    _WIDTH, _HEIGHT = 28, 16

    def __init__(self, name: str, is_on: bool) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setChecked(is_on)
        self.setAccessibleName(name)
        self.setFixedSize(self._WIDTH, self._HEIGHT)
        self._place = float(is_on)
        self._slide = QVariantAnimation(self, duration=tokens.DURATION_FAST)
        self._slide.valueChanged.connect(self._move_knob)
        self.toggled.connect(self._start_slide)

    def hitButton(self, _point) -> bool:
        return True

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = _smooth(self)
        fill = _mix(colors.surface_2, colors.accent_fill, self._place)
        _draw_frame(painter, self.rect(), fill, _mix(colors.border_strong, colors.accent_fill, self._place))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_mix(colors.text_muted, colors.accent_contrast, self._place))
        painter.drawRoundedRect(QRectF(3 + 12 * self._place, 3, 10, 10), 2, 2)

    def _start_slide(self, is_on: bool) -> None:
        self._slide.stop()
        self._slide.setStartValue(self._place)
        self._slide.setEndValue(float(is_on))
        self._slide.start()

    def _move_knob(self, place: float) -> None:
        self._place = place
        self.update()


class Select(_Control):
    chosen = Signal(str)
    about_to_open = Signal()

    def __init__(self, name: str, value: str, width: int) -> None:
        super().__init__()
        self.value = value
        self.options: list[str] = []
        self.setAccessibleName(f"{name}: {value}")
        self._name = name
        self.setFont(theme.sans(tokens.SIZE_TYPE_BODY))
        self.setFixedSize(width, tokens.SIZE_CONTROL_H)
        self.clicked.connect(self._open)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self._open()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = _smooth(self)
        _draw_frame(painter, self.rect(), colors.surface, colors.border_strong)
        painter.setPen(QColor(colors.text))
        painter.drawText(self.rect().adjusted(13, 0, -37, 0), Qt.AlignmentFlag.AlignVCenter, self.value)
        painter.setPen(_stroke(colors.text if self.underMouse() else colors.text_muted))
        middle = QPointF(self.width() - 19, self.height() / 2)
        painter.drawPolyline([middle + QPointF(-3, -1.5), middle + QPointF(0, 1.5), middle + QPointF(3, -1.5)])

    def _open(self) -> None:
        self.about_to_open.emit()
        layer = _Layer(self)
        layer.picked.connect(self._choose)
        layer.open_below(self)

    def _choose(self, value: str) -> None:
        if value == self.value:
            return
        self.value = value
        self.setAccessibleName(f"{self._name}: {value}")
        self.update()
        self.chosen.emit(value)


class _Layer(QFrame):
    picked = Signal(str)
    _ROWS = 6.5
    _SHADOW = 3

    def __init__(self, select: Select) -> None:
        flags = Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
        super().__init__(select, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._list = QListWidget()
        self._list.setFrameShape(QFrame.Shape.NoFrame)
        self._list.setAccessibleName(select.accessibleName())
        self._list.setMouseTracking(True)
        self._list.setCursor(Qt.CursorShape.PointingHandCursor)
        self._list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setItemDelegate(_OptionDelegate(select.value, self._list))
        self._list.setStyleSheet(_list_style())
        for option in select.options:
            item = QListWidgetItem(option, self._list)
            if option == select.value:
                self._list.setCurrentItem(item)
        self._list.itemEntered.connect(self._list.setCurrentItem)
        self._list.itemClicked.connect(self._pick)
        column = QVBoxLayout(self)
        column.setContentsMargins(5, 5, 5, 5 + self._SHADOW)
        column.addWidget(self._list)
        rows = min(len(select.options), self._ROWS)
        self.setFixedSize(select.width(), round(rows * tokens.SIZE_CONTROL_H) + 10 + self._SHADOW)

    def open_below(self, select: Select) -> None:
        corner = select.mapToGlobal(QPointF(0, select.height() + 4).toPoint())
        if corner.y() + self.height() > select.screen().availableGeometry().bottom():
            corner.setY(select.mapToGlobal(QPointF(0, 0).toPoint()).y() - 4 - self.height())
        self.move(corner)
        self.show()
        self._list.setFocus()
        self._list.scrollToItem(self._list.currentItem(), QListWidget.ScrollHint.PositionAtCenter)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._pick(self._list.currentItem())
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        colors = theme.colors()
        painter = _smooth(self)
        frame = self.rect().adjusted(0, 0, 0, -self._SHADOW)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.shadow_pop))
        painter.drawRoundedRect(frame.translated(0, self._SHADOW), tokens.SIZE_RADIUS_CARD, tokens.SIZE_RADIUS_CARD)
        _draw_frame(painter, frame, colors.room, colors.border_strong, tokens.SIZE_RADIUS_CARD)

    def _pick(self, item: QListWidgetItem | None) -> None:
        value = item.text() if item else None
        self.close()
        if value:
            self.picked.emit(value)


class _OptionDelegate(QStyledItemDelegate):
    def __init__(self, value: str, parent: QWidget) -> None:
        super().__init__(parent)
        self._value = value

    def sizeHint(self, _option, _index) -> QSize:
        return QSize(0, tokens.SIZE_CONTROL_H)

    def paint(self, painter: QPainter, option, index) -> None:
        colors = theme.colors()
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if option.state & QStyle.StateFlag.State_Selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colors.surface_2))
            painter.drawRoundedRect(option.rect.adjusted(0, 1, 0, -1), tokens.SIZE_RADIUS_CTL, tokens.SIZE_RADIUS_CTL)
        painter.setPen(QColor(colors.text))
        painter.setFont(theme.sans(tokens.SIZE_TYPE_BODY))
        words = index.data(Qt.ItemDataRole.DisplayRole)
        painter.drawText(option.rect.adjusted(8, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, words)
        if words == self._value:
            painter.setPen(_stroke(colors.accent))
            corner = QPointF(option.rect.right() - 27, option.rect.center().y() - 7.5)
            painter.drawPolyline([corner + QPointF(x, y) * (16 / 24) for x, y in ((20, 6), (9, 17), (4, 12))])
        painter.restore()


def _list_style() -> str:
    colors = theme.colors()
    return f"""
        QListWidget {{ background: transparent; outline: 0; }}
        QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; padding: 2px; }}
        QScrollBar::handle:vertical {{ background: {colors.border_strong}; border-radius: 2px; min-height: 24px; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    """


def _smooth(widget: QWidget) -> QPainter:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return painter


def _draw_frame(
    painter: QPainter, area: QRect, fill: str | QColor, border: str | QColor, radius: int = tokens.SIZE_RADIUS_CTL
) -> None:
    painter.setPen(QPen(QColor(border), 1))
    painter.setBrush(QColor(fill))
    painter.drawRoundedRect(QRectF(area).adjusted(0.5, 0.5, -0.5, -0.5), radius - 0.5, radius - 0.5)
    painter.setBrush(Qt.BrushStyle.NoBrush)


def _stroke(color: str) -> QPen:
    return QPen(
        QColor(color),
        tokens.SIZE_ICON_STROKE,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )


def _mix(start: str, end: str, share: float) -> QColor:
    first, last = QColor(start), QColor(end)
    return QColor(
        *(
            round(a + (b - a) * share)
            for a, b in zip(first.getRgb()[:3], last.getRgb()[:3], strict=True)
        )
    )
