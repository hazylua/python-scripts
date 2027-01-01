import cv2
import numpy as np

HEIGHT, WIDTH = 1080, 1920
SIZE = 48
GREEN = (90, 220, 90)
BLUE = (230, 170, 140)


def draw_scene(*buffs: tuple[int, int, int], hud: bool = True, light: int = 60) -> np.ndarray:
    """Draws rocky ground with the life globe's corner and one icon per (art, column, row)."""
    noise = np.random.default_rng(light).integers(0, light, (HEIGHT // 8, WIDTH // 8, 3), np.uint8)
    screen = cv2.resize(noise, (WIDTH, HEIGHT), interpolation=cv2.INTER_CUBIC)
    for art, column, row in buffs:
        left, top = slot(column, row)
        screen[top : top + SIZE, left : left + SIZE] = draw_icon(art)
    if hud:
        stone = np.random.default_rng(99).integers(40, 160, (18, 9, 3), np.uint8)
        screen[HEIGHT - 108 :, :54] = cv2.resize(stone, (54, 108), interpolation=cv2.INTER_CUBIC)
    return screen


def slot(column: int, row: int) -> tuple[int, int]:
    return 18 + round(72.6 * column), 5 + 88 * row


def middle_of(column: int, row: int) -> tuple[int, int]:
    left, top = slot(column, row)
    return left + SIZE // 2, top + SIZE // 2


def draw_icon(art: int) -> np.ndarray:
    blobs = np.random.default_rng(1000 + art).integers(0, 255, (5, 5, 3), np.uint8)
    icon = cv2.resize(blobs, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
    cv2.rectangle(icon, (0, 0), (SIZE - 1, SIZE - 1), GREEN if art % 2 else BLUE, 3)
    return icon
