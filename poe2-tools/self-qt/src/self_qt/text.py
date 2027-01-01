from PySide6.QtCore import QEvent, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPaintEvent, QTextLayout, QTextOption
from PySide6.QtWidgets import QLabel, QWidget

from . import theme, tokens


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
        self.setToolTip(words if len(self._wrap(words)) > self._lines else "")
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(0, self.height())

    def resizeEvent(self, event) -> None:
        self.show_message(self._words, self._color)
        super().resizeEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setPen(QColor(getattr(theme.colors(), self._color)))
        lines = self._wrap(self._words)
        metrics = QFontMetrics(self.font())
        if len(lines) > self._lines:
            rest = self._words[len("".join(lines[: self._lines - 1])) :]
            lines = [*lines[: self._lines - 1], metrics.elidedText(rest, Qt.TextElideMode.ElideRight, self.width())]
        top = (self._line_height - metrics.height()) / 2 + metrics.ascent()
        for number, line in enumerate(lines):
            painter.drawText(QPointF(0, number * self._line_height + top), line)

    def _wrap(self, words: str) -> list[str]:
        layout = QTextLayout(words, self.font())
        layout.setTextOption(_ANYWHERE)
        layout.beginLayout()
        lines = []
        while (line := layout.createLine()).isValid():
            line.setLineWidth(self.width())
            lines.append(words[line.textStart() : line.textStart() + line.textLength()])
        layout.endLayout()
        return lines


_ANYWHERE = QTextOption()
_ANYWHERE.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
