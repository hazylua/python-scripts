import ctypes
from collections.abc import Callable
from ctypes import wintypes

import mss
import numpy as np

from .session import GameWindow

_GAME_TITLE = "Path of Exile 2"

_user32 = ctypes.WinDLL("user32", use_last_error=True)


def _declare(function, result, *arguments) -> None:
    function.restype = result
    function.argtypes = arguments


_declare(_user32.GetForegroundWindow, wintypes.HWND)
_declare(_user32.GetWindowTextW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_declare(_user32.GetClientRect, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.RECT))
_declare(_user32.ClientToScreen, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.POINT))
_declare(_user32.GetCursorPos, wintypes.BOOL, ctypes.POINTER(wintypes.POINT))


def find_game() -> GameWindow | None:
    window = _user32.GetForegroundWindow()
    title = ctypes.create_unicode_buffer(len(_GAME_TITLE) + 2)
    _user32.GetWindowTextW(window, title, len(title))
    if title.value != _GAME_TITLE:
        return None
    size, corner = wintypes.RECT(), wintypes.POINT()
    _user32.GetClientRect(window, ctypes.byref(size))
    _user32.ClientToScreen(window, ctypes.byref(corner))
    if not size.right or not size.bottom:
        return None
    return GameWindow(corner.x, corner.y, size.right, size.bottom)


def cursor() -> tuple[int, int]:
    point = wintypes.POINT()
    _user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def open_camera() -> Callable[[GameWindow], np.ndarray]:
    camera = mss.mss()

    def take_picture(area: GameWindow) -> np.ndarray:
        shot = camera.grab({"left": area.left, "top": area.top, "width": area.width, "height": area.height})
        return np.ascontiguousarray(np.asarray(shot)[:, :, :3])

    return take_picture
