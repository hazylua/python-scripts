import re
from dataclasses import dataclass

from .icons import Box

_SMALL_WORDS = {"a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "the", "to", "with"}
_FARTHEST = 0.35


@dataclass(frozen=True)
class Line:
    text: str
    box: Box


def tooltip_area(icon: Box, screen_height: int) -> Box:
    return Box(
        max(0, icon.left - round(0.3 * screen_height)),
        0,
        icon.right + round(0.9 * screen_height),
        icon.bottom + round(0.45 * screen_height),
    )


def pick_name(lines: list[Line], icon: Box, screen_height: int) -> str | None:
    blocks = _group_into_blocks([line for line in lines if _has_word(line.text)])
    near = [(_distance(_around(block), icon), block) for block in blocks]
    near = [(distance, block) for distance, block in near if distance <= _FARTHEST * screen_height]
    if not near:
        return None
    _, tooltip = min(near, key=lambda pair: pair[0])
    first = tooltip[0]
    title = sorted((line for line in tooltip if _same_row(line, first)), key=lambda line: line.box.left)
    return tidy_name(" ".join(line.text for line in title)) or None


def tidy_name(text: str) -> str:
    kept = re.sub(r"[^\w' -]", " ", text.replace("’", "'"))
    words = kept.split()
    if not kept.isupper():
        return " ".join(words)
    return " ".join(
        word.lower() if index and word.lower() in _SMALL_WORDS else word[0] + word[1:].lower()
        for index, word in enumerate(words)
    )


def _has_word(text: str) -> bool:
    return re.search(r"[^\W\d_]{3}", text) is not None


def _group_into_blocks(lines: list[Line]) -> list[list[Line]]:
    blocks: list[list[Line]] = []
    for line in sorted(lines, key=lambda line: line.box.top):
        block = next((block for block in blocks if _continues(line, block)), None)
        if block:
            block.append(line)
        else:
            blocks.append([line])
    return blocks


def _continues(line: Line, block: list[Line]) -> bool:
    around = _around(block)
    height = line.box.bottom - line.box.top
    beside = max(line.box.left - around.right, around.left - line.box.right)
    return line.box.top - around.bottom < height and beside < height


def _same_row(line: Line, other: Line) -> bool:
    middle = (line.box.top + line.box.bottom) / 2
    return other.box.top < middle < other.box.bottom


def _around(block: list[Line]) -> Box:
    boxes = [line.box for line in block]
    return Box(
        min(box.left for box in boxes),
        min(box.top for box in boxes),
        max(box.right for box in boxes),
        max(box.bottom for box in boxes),
    )


def _distance(box: Box, other: Box) -> float:
    across = max(box.left - other.right, other.left - box.right, 0)
    down = max(box.top - other.bottom, other.top - box.bottom, 0)
    return (across**2 + down**2) ** 0.5
