import ctypes
import time
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes

_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


def _declare(function, result, *arguments) -> None:
    function.restype = result
    function.argtypes = arguments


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
