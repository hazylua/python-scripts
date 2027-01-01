import json
import re
from dataclasses import dataclass
from importlib.resources import files

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath

from .tokens import Colors

_DRAWING = json.loads(files("self_qt").joinpath("wordmark.json").read_text(encoding="utf-8"))
_COMMAND = re.compile(r"([a-zA-Z])([^a-zA-Z]*)")
_NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)")


@dataclass(frozen=True)
class Shape:
    path: QPainterPath
    color: str


@dataclass(frozen=True)
class Wordmark:
    shapes: tuple[Shape, ...]
    caret: QPainterPath
    width: float


def compose(name: str, colors: Colors) -> Wordmark:
    scheme, caret = _DRAWING["scheme"], _DRAWING["caret"]
    shapes = [
        Shape(_to_path(scheme["shapes"]["scheme"]), colors.brand),
        Shape(_to_path(scheme["shapes"]["scheme-end"]), colors.brand_scheme_end),
    ]
    *first_words, last_word = name.split("-")
    end = scheme["advance"]
    for word in first_words:
        end = _write(shapes, end, word, colors.brand_haze) + _DRAWING["word-gap"]
    end = _write(shapes, end, last_word, colors.text) + caret["before"]
    return Wordmark(tuple(shapes), _to_path(caret["shape"]).translated(end, 0), end + caret["advance"])


def height() -> float:
    return _DRAWING["box"]["height"]


def draw(painter: QPainter, wordmark: Wordmark, area: QRectF) -> None:
    _prepare(painter, area)
    for shape in wordmark.shapes:
        painter.fillPath(shape.path, QColor(shape.color))
    painter.restore()


def draw_caret(painter: QPainter, wordmark: Wordmark, area: QRectF, color: str) -> None:
    _prepare(painter, area)
    painter.fillPath(wordmark.caret, QColor(color))
    painter.restore()


def _prepare(painter: QPainter, area: QRectF) -> None:
    painter.save()
    painter.translate(area.topLeft())
    painter.scale(area.height() / height(), area.height() / height())
    painter.translate(0, -_DRAWING["box"]["top"])


def _write(shapes: list[Shape], x: float, word: str, color: str) -> float:
    for index, letter in enumerate(word):
        glyph = _DRAWING["glyphs"][letter]
        if index:
            x += _DRAWING["kerning"].get(word[index - 1 : index + 1], 0)
        shapes.append(Shape(_to_path(glyph["d"]).translated(x, 0), color))
        x += glyph["advance"]
    return x


def _to_path(drawing: str) -> QPainterPath:
    path = QPainterPath()
    for command, values in _COMMAND.findall(drawing):
        numbers = [float(number) for number in _NUMBER.findall(values)]
        if command == "M":
            path.moveTo(*numbers[:2])
            numbers = numbers[2:]
            command = "L"
        if command == "z":
            path.closeSubpath()
            continue
        size = {"L": 2, "l": 2, "h": 1, "v": 1, "q": 4}[command]
        for start in range(0, len(numbers), size):
            _add_step(path, command, numbers[start : start + size])
    return path


def _add_step(path: QPainterPath, command: str, step: list[float]) -> None:
    at = path.currentPosition()
    match command:
        case "L":
            path.lineTo(*step)
        case "l":
            path.lineTo(at + QPointF(*step))
        case "h":
            path.lineTo(at + QPointF(step[0], 0))
        case "v":
            path.lineTo(at + QPointF(0, step[0]))
        case "q":
            path.quadTo(at + QPointF(*step[:2]), at + QPointF(*step[2:]))
