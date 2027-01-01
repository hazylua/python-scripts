import ctypes
import winreg
from ctypes import wintypes
from importlib.resources import files
from pathlib import Path

_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
_ERROR_ALREADY_EXISTS = 183
_DARK_TITLE_BAR = 20
_THEME_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32.CreateEventW.restype = wintypes.HANDLE
_kernel32.CreateEventW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.SetEvent.argtypes = (wintypes.HANDLE,)
_kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
_user32.SetProcessDpiAwarenessContext.argtypes = (ctypes.c_void_p,)
_user32.GetParent.restype = wintypes.HWND
_user32.GetParent.argtypes = (wintypes.HWND,)


def use_real_pixels() -> None:
    _user32.SetProcessDpiAwarenessContext(_PER_MONITOR_AWARE_V2)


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


def has_light_apps() -> bool:
    return _reads_light("AppsUseLightTheme")


def has_light_taskbar() -> bool:
    return _reads_light("SystemUsesLightTheme")


def darken_title_bar(window: int) -> None:
    dark = ctypes.c_int(1)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        wintypes.HWND(_user32.GetParent(window)), _DARK_TITLE_BAR, ctypes.byref(dark), ctypes.sizeof(dark)
    )


def icon_file(name: str) -> Path:
    return Path(str(files("poe2_tools").joinpath("icons", name)))


def _reads_light(value: str) -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _THEME_KEY) as key:
            return winreg.QueryValueEx(key, value)[0] == 1
    except OSError:
        return True
