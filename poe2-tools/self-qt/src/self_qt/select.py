from PySide6.QtCore import QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QFrame, QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget

from . import theme, tokens
from .controls import Control
from .painting import draw_frame, scroll_style, smooth, stroke


class Select(Control):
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
        painter = smooth(self)
        draw_frame(painter, self.rect(), colors.surface, colors.border_strong)
        painter.setPen(QColor(colors.text))
        painter.drawText(self.rect().adjusted(13, 0, -37, 0), Qt.AlignmentFlag.AlignVCenter, self.value)
        painter.setPen(stroke(colors.text if self.underMouse() else colors.text_muted))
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
        self._list.setStyleSheet(scroll_style())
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
        painter = smooth(self)
        frame = self.rect().adjusted(0, 0, 0, -self._SHADOW)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.shadow_pop))
        painter.drawRoundedRect(frame.translated(0, self._SHADOW), tokens.SIZE_RADIUS_LAYER, tokens.SIZE_RADIUS_LAYER)
        draw_frame(painter, frame, colors.room, colors.border_strong, tokens.SIZE_RADIUS_LAYER)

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
            painter.setPen(stroke(colors.accent))
            corner = QPointF(option.rect.right() - 27, option.rect.center().y() - 7.5)
            painter.drawPolyline([corner + QPointF(x, y) * (16 / 24) for x, y in ((20, 6), (9, 17), (4, 12))])
        painter.restore()
