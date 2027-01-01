from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPaintEvent, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QListWidget, QListWidgetItem, QStyledItemDelegate

from . import theme, tokens
from .painting import draw_words, scroll_style
from .text import wrap

_TILE = QSize(70, 76)
_PICTURE = 48
_ROW = 24
_NUMBER = 24
_FADED = 0.35
_ENTRY = Qt.ItemDataRole.UserRole


@dataclass(frozen=True)
class Entry:
    name: str
    picture: bytes | None = None
    is_on: bool = False


class Entries(QListWidget):
    """Lists entries as tiles when they have pictures, and as numbered rows when they don't."""

    def __init__(self, name: str, when_empty: str) -> None:
        super().__init__()
        self._when_empty = when_empty
        self._entries: tuple[Entry, ...] = ()
        self.setAccessibleName(name)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setMovement(QListWidget.Movement.Static)
        self.setItemDelegate(_EntryDelegate(self))
        self.setStyleSheet(scroll_style())

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ApplicationPaletteChange:
            self.setStyleSheet(scroll_style())
        super().changeEvent(event)

    def show_entries(self, entries: Sequence[Entry]) -> None:
        entries = tuple(entries)
        if entries == self._entries:
            return
        has_more = len(entries) > len(self._entries)
        place = self.verticalScrollBar().value()
        self._entries = entries
        self.clear()
        has_pictures = any(entry.picture for entry in entries)
        self.setFlow(QListWidget.Flow.LeftToRight if has_pictures else QListWidget.Flow.TopToBottom)
        self.setWrapping(has_pictures)
        for entry in entries:
            item = QListWidgetItem(entry.name, self)
            item.setToolTip(entry.name)
            item.setData(_ENTRY, _Drawn(entry))
            item.setSizeHint(_TILE if has_pictures else QSize(0, _ROW))
        self.doItemsLayout()
        if has_more:
            self.scrollToBottom()
        else:
            self.verticalScrollBar().setValue(place)

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._entries:
            super().paintEvent(event)
            return
        painter = QPainter(self.viewport())
        painter.setFont(theme.sans(tokens.SIZE_TYPE_SMALL))
        painter.setPen(QColor(theme.colors().text_muted))
        room = self.viewport().rect().adjusted(24, 0, -24, 0)
        lines = [line.rstrip() for line in wrap(self._when_empty, painter.font(), room.width())]
        height = round(tokens.SIZE_TYPE_SMALL * 1.45)
        top = room.center().y() - len(lines) * height // 2
        for number, line in enumerate(lines):
            left = room.center().x() - painter.fontMetrics().horizontalAdvance(line) // 2
            draw_words(painter, QRect(left, top + number * height, room.width(), height), line)


class _Drawn:
    def __init__(self, entry: Entry) -> None:
        self.entry = entry
        self.picture = QImage.fromData(entry.picture) if entry.picture else None


class _EntryDelegate(QStyledItemDelegate):
    def paint(self, painter: QPainter, option, index) -> None:
        drawn = index.data(_ENTRY)
        painter.save()
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        if drawn.picture:
            _draw_tile(painter, option.rect, drawn.entry, drawn.picture)
        else:
            _draw_row(painter, option.rect, drawn.entry, index.row() + 1)
        painter.restore()


def _draw_tile(painter: QPainter, area: QRect, entry: Entry, picture: QImage) -> None:
    colors = theme.colors()
    place = QRectF(area.left() + 2, area.top() + 2, _PICTURE, _PICTURE)
    shape = QPainterPath()
    shape.addRoundedRect(place, tokens.SIZE_RADIUS_CTL, tokens.SIZE_RADIUS_CTL)
    painter.save()
    painter.setClipPath(shape)
    painter.setOpacity(1 if entry.is_on else _FADED)
    painter.drawImage(place, picture)
    painter.restore()
    if entry.is_on:
        painter.setPen(QPen(QColor(colors.brand), 2))
        painter.drawRoundedRect(place.adjusted(-1, -1, 1, 1), tokens.SIZE_RADIUS_CTL + 1, tokens.SIZE_RADIUS_CTL + 1)
    painter.setFont(theme.sans(tokens.SIZE_TYPE_META))
    painter.setPen(QColor(colors.text if entry.is_on else colors.text_muted))
    below = QRect(area.left() + 2, round(place.bottom()) + 4, area.width() - 6, 18)
    name = painter.fontMetrics().elidedText(entry.name, Qt.TextElideMode.ElideRight, below.width())
    draw_words(painter, below, name)


def _draw_row(painter: QPainter, area: QRect, entry: Entry, number: int) -> None:
    colors = theme.colors()
    painter.setFont(theme.sans(tokens.SIZE_TYPE_META))
    painter.setPen(QColor(colors.text_muted))
    draw_words(painter, area, str(number))
    painter.setFont(theme.sans(tokens.SIZE_TYPE_SMALL))
    painter.setPen(QColor(colors.text))
    words = area.adjusted(_NUMBER, 0, -8, 0)
    name = painter.fontMetrics().elidedText(entry.name, Qt.TextElideMode.ElideRight, words.width())
    draw_words(painter, words, name)
