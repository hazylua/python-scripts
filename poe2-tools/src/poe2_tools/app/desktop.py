import ctypes
import winreg
from ctypes import wintypes
from importlib.resources import files
from pathlib import Path

_ERROR_ALREADY_EXISTS = 183
_DARK_TITLE_BAR = 20
_TITLE_BAR_COLOR = 35
_THEME_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateEventW.restype = wintypes.HANDLE
_kernel32.CreateEventW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.SetEvent.argtypes = (wintypes.HANDLE,)
_kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)


def use_own_taskbar_icon() -> None:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("poe2-tools")


def open_or_signal_running() -> int | None:
    asked_to_open = _kernel32.CreateEventW(None, False, False, "poe2-tools-open")
    if ctypes.get_last_error() != _ERROR_ALREADY_EXISTS:
        return asked_to_open
    _kernel32.SetEvent(asked_to_open)
    return None


def is_signaled(asked_to_open: int) -> bool:
    return _kernel32.WaitForSingleObject(asked_to_open, 0) == 0


def has_light_taskbar() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _THEME_KEY) as key:
            return winreg.QueryValueEx(key, "SystemUsesLightTheme")[0] == 1
    except OSError:
        return True


def color_title_bar(window: int, color: str, is_dark: bool) -> None:
    red, green, blue = (int(color[start : start + 2], 16) for start in (1, 3, 5))
    for attribute, value in ((_DARK_TITLE_BAR, int(is_dark)), (_TITLE_BAR_COLOR, red | green << 8 | blue << 16)):
        content = ctypes.c_int(value)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(window), attribute, ctypes.byref(content), ctypes.sizeof(content)
        )


def icon_file(name: str) -> Path:
    return Path(str(files("poe2_tools").joinpath("icons", name)))
