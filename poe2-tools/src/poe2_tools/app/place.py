from pathlib import Path

from PySide6.QtCore import QByteArray
from PySide6.QtWidgets import QWidget


def save(path: Path, window: QWidget) -> None:
    path.write_bytes(window.saveGeometry().data())


def restore(path: Path, window: QWidget) -> None:
    if path.exists():
        window.restoreGeometry(QByteArray(path.read_bytes()))
