import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class Folder:
    path: Path

    @property
    def buffs(self) -> Path:
        return self.path / "buffs"

    @property
    def life_globe(self) -> Path:
        return self.path / "life-globe.png"

    @property
    def last_capture(self) -> Path:
        return self.path / "last-capture.png"

    @property
    def tunes(self) -> Path:
        return self.path / "tunes.json"


def save_picture(path: Path, picture: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cv2.imencode(".png", picture)[1].tobytes())


def read_picture(path: Path) -> np.ndarray | None:
    content = read_image(path)
    return cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR) if content else None


def read_image(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def fingerprint(picture: np.ndarray) -> str:
    return hashlib.sha256(picture.tobytes()).hexdigest()[:16]


def save_tunes(path: Path, tunes: dict[str, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(tunes, indent=2), encoding="utf-8")


def read_tunes(path: Path) -> dict[str, int]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def list_versions(folder: Path) -> dict[Path, int]:
    if not folder.is_dir():
        return {}
    versions = {}
    for path in sorted(folder.glob("*.png")):
        try:
            versions[path] = path.stat().st_mtime_ns
        except FileNotFoundError:
            continue
    return versions
