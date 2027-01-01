from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPaintEvent, QTextLayout, QTextOption
from PySide6.QtWidgets import QLabel, QWidget

from . import theme, tokens
from .painting import draw_words


class Text(QLabel):
    def __init__(self, text: str, font: QFont, color: str = "text") -> None:
        super().__init__(text)
        self._color = color
        self.setFont(font)
        self.setTextFormat(Qt.TextFormat.PlainText)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setPen(QColor(getattr(theme.colors(), self._color)))
        draw_words(painter, self.contentsRect(), self.text())


class Message(QWidget):
    def __init__(self, lines: int) -> None:
        super().__init__()
        self._words = ""
        self._color = "text_muted"
        self._lines = lines
        self.setFont(theme.sans(tokens.SIZE_TYPE_META))
        self._line_height = round(tokens.SIZE_TYPE_META * 1.4)
        self.setFixedHeight(lines * self._line_height)

    def show_message(self, words: str, color: str = "text_muted") -> None:
        self._words, self._color = words, color
        self.setAccessibleName(words)
        self.setToolTip(words if len(wrap(words, self.font(), self.width())) > self._lines else "")
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(0, self.height())

    def resizeEvent(self, event) -> None:
        self.show_message(self._words, self._color)
        super().resizeEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setPen(QColor(getattr(theme.colors(), self._color)))
        lines = wrap(self._words, self.font(), self.width())
        if len(lines) > self._lines:
            metrics = QFontMetrics(self.font())
            rest = self._words[len("".join(lines[: self._lines - 1])) :]
            lines = [*lines[: self._lines - 1], metrics.elidedText(rest, Qt.TextElideMode.ElideRight, self.width())]
        for number, line in enumerate(lines):
            draw_words(painter, QRect(0, number * self._line_height, self.width(), self._line_height), line)


def wrap(words: str, font: QFont, width: int) -> list[str]:
    layout = QTextLayout(words, font)
    layout.setTextOption(_ANYWHERE)
    layout.beginLayout()
    lines = []
    while (line := layout.createLine()).isValid():
        line.setLineWidth(width)
        lines.append(words[line.textStart() : line.textStart() + line.textLength()])
    layout.endLayout()
    return lines


_ANYWHERE = QTextOption()
_ANYWHERE.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
