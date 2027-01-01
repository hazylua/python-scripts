import ctypes
from collections.abc import Callable, Iterator
from ctypes import wintypes
from typing import Literal

import mss
import numpy as np

from .session import GameWindow

_GAME_TITLE = "Path of Exile 2"
_MOD_NOREPEAT = 0x4000
_VK_F1 = 0x70
_WM_HOTKEY = 0x0312
_WM_TIMER = 0x0113
_HOTKEY_ID = 1
_TICK_MS = 150
_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)

_user32 = ctypes.WinDLL("user32", use_last_error=True)


class KeyTaken(Exception):
    pass


def _declare(function, result, *arguments) -> None:
    function.restype = result
    function.argtypes = arguments


_declare(_user32.RegisterHotKey, wintypes.BOOL, wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
_declare(_user32.UnregisterHotKey, wintypes.BOOL, wintypes.HWND, ctypes.c_int)
_declare(_user32.SetTimer, ctypes.c_size_t, wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p)
_declare(_user32.KillTimer, wintypes.BOOL, wintypes.HWND, ctypes.c_size_t)
_declare(_user32.GetMessageW, ctypes.c_int, ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)
_declare(_user32.GetForegroundWindow, wintypes.HWND)
_declare(_user32.GetWindowTextW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_declare(_user32.GetClientRect, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.RECT))
_declare(_user32.ClientToScreen, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.POINT))
_declare(_user32.GetCursorPos, wintypes.BOOL, ctypes.POINTER(wintypes.POINT))
_declare(_user32.SetProcessDpiAwarenessContext, wintypes.BOOL, ctypes.c_void_p)


def use_real_pixels() -> None:
    _user32.SetProcessDpiAwarenessContext(_PER_MONITOR_AWARE_V2)


def key_and_ticks(function_key: int) -> Iterator[Literal["key", "tick"]]:
    if not _user32.RegisterHotKey(None, _HOTKEY_ID, _MOD_NOREPEAT, _VK_F1 + function_key - 1):
        raise KeyTaken(function_key)
    timer = _user32.SetTimer(None, 0, _TICK_MS, None)
    message = wintypes.MSG()
    try:
        while _user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == _WM_HOTKEY:
                yield "key"
            elif message.message == _WM_TIMER:
                yield "tick"
    finally:
        _user32.KillTimer(None, timer)
        _user32.UnregisterHotKey(None, _HOTKEY_ID)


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
