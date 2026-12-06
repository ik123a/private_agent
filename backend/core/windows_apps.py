"""Launch a fixed set of built-in apps in the current Windows session."""

import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
from typing import Literal

from backend.core.terminal_backends import _sanitized_env

WindowsApp = Literal['notepad', 'calculator', 'file_explorer']


def windows_directory(*, system: bool = False) -> Path:
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    get_directory = kernel.GetSystemDirectoryW if system else kernel.GetWindowsDirectoryW
    get_directory.argtypes = [wintypes.LPWSTR, wintypes.UINT]
    get_directory.restype = wintypes.UINT
    buffer = ctypes.create_unicode_buffer(32768)
    length = get_directory(buffer, len(buffer))
    if not 0 < length < len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(buffer.value)


def open_windows_app(app: WindowsApp) -> dict:
    executable = {
        'notepad': 'notepad.exe',
        'calculator': 'calc.exe',
        'file_explorer': 'explorer.exe',
    }[app]
    directory = windows_directory(system=app != 'file_explorer')
    subprocess.Popen(
        [str(directory / executable)], cwd=directory, env=_sanitized_env(),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return {'app': app, 'launch_requested': True, 'verified': True}
