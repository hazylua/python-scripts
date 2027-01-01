import ctypes
from collections.abc import Callable, Iterator
from ctypes import wintypes

from .tool import Event

KEYS = {f"F{number}": number for number in range(1, 25)}

_MOD_NOREPEAT = 0x4000
_VK_F1 = 0x70
_WM_HOTKEY = 0x0312
_WM_TIMER = 0x0113
_HOTKEY_ID = 1


class KeyTaken(Exception):
    pass


def key_and_ticks(key: str, tick_ms: int, is_stopped: Callable[[], bool]) -> Iterator[Event]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.RegisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
    user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)
    user32.SetTimer.restype = ctypes.c_size_t
    user32.SetTimer.argtypes = (wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p)
    user32.KillTimer.argtypes = (wintypes.HWND, ctypes.c_size_t)
    user32.GetMessageW.argtypes = (ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)

    if not user32.RegisterHotKey(None, _HOTKEY_ID, _MOD_NOREPEAT, _VK_F1 + KEYS[key] - 1):
        raise KeyTaken(key)
    timer = user32.SetTimer(None, 0, tick_ms, None)
    message = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0 and not is_stopped():
            if message.message == _WM_HOTKEY:
                yield "key"
            elif message.message == _WM_TIMER:
                yield "tick"
    finally:
        user32.KillTimer(None, timer)
        user32.UnregisterHotKey(None, _HOTKEY_ID)
