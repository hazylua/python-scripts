import ctypes
import time
import winsound
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from ctypes import wintypes
from pathlib import Path
from typing import Literal

_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002
_MOD_NOREPEAT = 0x4000
_VK_F1 = 0x70
_WM_HOTKEY = 0x0312
_WM_TIMER = 0x0113
_HOTKEY_ID = 1
_TICK_MS = 50

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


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
_declare(_user32.GetClipboardSequenceNumber, wintypes.DWORD)
_declare(_user32.OpenClipboard, wintypes.BOOL, wintypes.HWND)
_declare(_user32.CloseClipboard, wintypes.BOOL)
_declare(_user32.EmptyClipboard, wintypes.BOOL)
_declare(_user32.GetClipboardData, wintypes.HANDLE, wintypes.UINT)
_declare(_user32.SetClipboardData, wintypes.HANDLE, wintypes.UINT, wintypes.HANDLE)
_declare(_kernel32.GlobalAlloc, wintypes.HGLOBAL, wintypes.UINT, ctypes.c_size_t)
_declare(_kernel32.GlobalFree, wintypes.HGLOBAL, wintypes.HGLOBAL)
_declare(_kernel32.GlobalLock, ctypes.c_void_p, wintypes.HGLOBAL)
_declare(_kernel32.GlobalUnlock, wintypes.BOOL, wintypes.HGLOBAL)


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


def clipboard_version() -> int:
    return _user32.GetClipboardSequenceNumber()


def read_clipboard() -> str:
    with _open_clipboard():
        handle = _user32.GetClipboardData(_CF_UNICODETEXT)
        if not handle:
            return ""
        address = _kernel32.GlobalLock(handle)
        if not address:
            return ""
        try:
            return ctypes.wstring_at(address)
        finally:
            _kernel32.GlobalUnlock(handle)


def write_clipboard(text: str) -> None:
    content = ctypes.create_unicode_buffer(text.replace("\n", "\r\n"))
    with _open_clipboard():
        _user32.EmptyClipboard()
        handle = _kernel32.GlobalAlloc(_GMEM_MOVEABLE, ctypes.sizeof(content))
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        ctypes.memmove(_kernel32.GlobalLock(handle), content, ctypes.sizeof(content))
        _kernel32.GlobalUnlock(handle)
        if not _user32.SetClipboardData(_CF_UNICODETEXT, handle):
            error = ctypes.WinError(ctypes.get_last_error())
            _kernel32.GlobalFree(handle)
            raise error


def play(wav: Path) -> None:
    no_audio_device = RuntimeError
    with suppress(no_audio_device):
        winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


@contextmanager
def _open_clipboard() -> Iterator[None]:
    for _ in range(10):
        if _user32.OpenClipboard(None):
            break
        time.sleep(0.02)
    else:
        raise BlockingIOError(ctypes.get_last_error())
    try:
        yield
    finally:
        _user32.CloseClipboard()
