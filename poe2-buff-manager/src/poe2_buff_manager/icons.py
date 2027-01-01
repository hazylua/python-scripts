from dataclasses import dataclass

import cv2
import numpy as np

_SIZES = (0.044, 0.052)
_FIRST_LEFT, _SPACING, _FIRST_TOP = 0.0167, 0.0672, 0.0046
_SLOT_BONUS = 15.0
_WEAKEST_FRAME = 27.0
_BORDER = 0.17
_MATCH = 0.8
_STILL_MATCH = 0.7
_COLOR_DIFFERENCE = 40.0
_NUDGE = 3


@dataclass(frozen=True)
class Box:
    left: int
    top: int
    right: int
    bottom: int


@dataclass(frozen=True)
class Sighting:
    left: int
    top: int


def find_icon(screen: np.ndarray, cursor: tuple[int, int]) -> Box | None:
    height = screen.shape[0]
    smallest, largest = (round(share * height) for share in _SIZES)
    x, y = cursor
    left, top = max(0, x - largest), max(0, y - largest)
    around = screen[top : y + largest + 1, left : x + largest + 1].astype(np.float32)
    if min(around.shape[:2]) <= smallest:
        return None
    across = np.abs(np.diff(around, axis=1)).max(axis=2)
    down = np.abs(np.diff(around, axis=0)).max(axis=2)
    across_sums = np.vstack([np.zeros(across.shape[1]), np.cumsum(across, axis=0)])
    down_sums = np.hstack([np.zeros((down.shape[0], 1)), np.cumsum(down, axis=1)])

    best_score, best = _WEAKEST_FRAME, None
    for size in range(smallest, largest + 1):
        sides = (across_sums[size:] - across_sums[:-size]) / size
        levels = (down_sums[:, size:] - down_sums[:, :-size]) / size
        rows = min(sides.shape[0], levels.shape[0] - size)
        columns = min(levels.shape[1], sides.shape[1] - size)
        if rows <= 0 or columns <= 0:
            continue
        boxes_left, boxes_top = left + 1 + np.arange(columns), top + 1 + np.arange(rows)
        edges = np.stack(
            [
                sides[:rows, :columns],
                sides[:rows, size : size + columns],
                levels[:rows, :columns],
                levels[size : size + rows, :columns],
            ]
        )
        score = edges.min(axis=0) + edges.mean(axis=0) / 2
        score += _slot_bonus(boxes_left, boxes_top, height)
        score[:, (boxes_left > x) | (boxes_left + size <= x)] = 0
        score[(boxes_top > y) | (boxes_top + size <= y)] = 0
        row, column = np.unravel_index(score.argmax(), score.shape)
        if score[row, column] > best_score:
            box_left, box_top = left + int(column) + 1, top + int(row) + 1
            best_score, best = score[row, column], Box(box_left, box_top, box_left + size, box_top + size)
    return best


def _slot_bonus(lefts: np.ndarray, tops: np.ndarray, height: int) -> np.ndarray:
    steps = (lefts / height - _FIRST_LEFT) / _SPACING
    beside = np.abs(steps - np.round(steps)) * _SPACING * height
    above = np.abs(tops - _FIRST_TOP * height)
    return (_SLOT_BONUS / 2) * (_closeness(above)[:, None] + _closeness(beside)[None, :])


def _closeness(pixels: np.ndarray) -> np.ndarray:
    return np.exp(-((pixels / 3) ** 2))


def cut_picture(screen: np.ndarray, icon: Box) -> np.ndarray:
    inset = round((icon.right - icon.left) * _BORDER)
    return screen[icon.top + inset : icon.bottom - inset, icon.left + inset : icon.right - inset].copy()


def find_picture(bar: np.ndarray, picture: np.ndarray, last: Sighting | None) -> Sighting | None:
    if last:
        score, found = _match_near(bar, picture, last)
        if score >= _STILL_MATCH:
            return found
    _, rough = _best_match(_halve(bar), _halve(picture))
    score, found = _match_near(bar, picture, Sighting(rough.left * 2, rough.top * 2))
    return found if score >= _MATCH else None


def _match_near(bar: np.ndarray, picture: np.ndarray, spot: Sighting) -> tuple[float, Sighting]:
    height, width = picture.shape[:2]
    top, left = max(0, spot.top - _NUDGE), max(0, spot.left - _NUDGE)
    score, found = _best_match(bar[top : spot.top + height + _NUDGE, left : spot.left + width + _NUDGE], picture)
    return score, Sighting(left + found.left, top + found.top)


def _halve(image: np.ndarray) -> np.ndarray:
    return cv2.resize(image, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)


def looks_like(shown: np.ndarray, expected: np.ndarray) -> bool:
    return shown.shape == expected.shape and _best_match(shown, expected)[0] >= _STILL_MATCH


def _best_match(area: np.ndarray, picture: np.ndarray) -> tuple[float, Sighting]:
    if area.shape[0] < picture.shape[0] or area.shape[1] < picture.shape[1]:
        return 0.0, Sighting(0, 0)
    scores = np.nan_to_num(cv2.matchTemplate(area, picture, cv2.TM_CCOEFF_NORMED), nan=0, posinf=0, neginf=0)
    _, score, _, (left, top) = cv2.minMaxLoc(scores)
    height, width = picture.shape[:2]
    if cv2.absdiff(area[top : top + height, left : left + width], picture).mean() > _COLOR_DIFFERENCE:
        return 0.0, Sighting(left, top)
    return score, Sighting(left, top)
