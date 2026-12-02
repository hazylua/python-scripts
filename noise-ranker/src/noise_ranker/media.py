"""Media files on disk, and the ffmpeg calls that decode their audio."""

import shutil
import subprocess
import tempfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import numpy as np

# Picked up when scanning a folder. Files named on the command line are read
# whatever their extension.
MEDIA_EXTENSIONS = frozenset(
    {
        # video
        ".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".wmv", ".3gp", ".3g2", ".mts", ".m2ts",
        # audio
        ".m4a", ".mp3", ".wav", ".aac", ".ogg", ".oga", ".opus", ".flac", ".amr", ".wma",
        ".aif", ".aiff", ".caf",
    }
)

_BYTES_PER_SAMPLE = 4  # float32


class AudioReadError(Exception):
    """ffmpeg could not decode the audio: unreadable file or no audio stream."""


@dataclass(frozen=True)
class Clip:
    start_s: float
    duration_s: float


def is_ffmpeg_installed() -> bool:
    return shutil.which("ffmpeg") is not None


def find_media_files(paths: Iterable[Path]) -> list[Path]:
    """Expand folders into the media files under them, recursively.

    Files passed directly are kept as they are. Hidden files and folders are
    skipped, which also skips the "._" metadata files macOS leaves next to media
    on external drives. Duplicates are dropped; order follows the arguments, and
    each folder's files are sorted.
    """
    found: dict[Path, None] = {}
    for path in paths:
        if not path.is_dir():
            found[path] = None
            continue
        for file in sorted(path.rglob("*")):
            hidden = any(part.startswith(".") for part in file.relative_to(path).parts)
            if file.suffix.lower() in MEDIA_EXTENSIONS and not hidden and file.is_file():
                found[file] = None
    return list(found)


def read_audio(path: Path, sample_rate: int, chunk_samples: int) -> Iterator[np.ndarray]:
    """Decode the first audio stream of `path` to mono float32 samples at `sample_rate`.

    Yields chunks of exactly `chunk_samples` samples; only the last may be
    shorter. Raises AudioReadError after the last chunk if ffmpeg failed.
    """
    yield from _decode(_command(path, sample_rate, []), chunk_samples)


def read_clip(path: Path, sample_rate: int, clip: Clip) -> np.ndarray:
    """Decode one stretch of the first audio stream, the same way as `read_audio`.

    Raises AudioReadError if ffmpeg fails.
    """
    seek = ["-ss", f"{clip.start_s:.3f}", "-t", f"{clip.duration_s:.3f}"]
    chunks = list(_decode(_command(path, sample_rate, seek), sample_rate))
    return np.concatenate(chunks) if chunks else np.empty(0, dtype=np.float32)


def _command(path: Path, sample_rate: int, input_options: list[str]) -> list[str]:
    return [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        *input_options,
        # "file:" stops ffmpeg from reading a name like "concat:x" as a protocol.
        "-i", f"file:{path}",
        "-map", "0:a:0", "-ac", "1", "-ar", str(sample_rate),
        "-f", "f32le", "pipe:1",
    ]


def _decode(command: list[str], chunk_samples: int) -> Iterator[np.ndarray]:
    chunk_bytes = chunk_samples * _BYTES_PER_SAMPLE
    # ffmpeg's messages go to a file: an unread stderr pipe can fill up on a badly
    # damaged file and stall ffmpeg.
    with tempfile.TemporaryFile() as messages:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=messages)
        try:
            while chunk := _read_exactly(process.stdout, chunk_bytes):
                whole = len(chunk) - len(chunk) % _BYTES_PER_SAMPLE  # a crash can cut a sample short
                yield np.frombuffer(chunk[:whole], dtype="<f4")
            returncode = process.wait()
        finally:
            if process.returncode is None:  # the caller stopped reading early
                process.kill()
                process.wait()
            process.stdout.close()
        if returncode != 0:
            messages.seek(0)
            raise AudioReadError(_describe_failure(messages.read(), returncode))


def _read_exactly(stream: BinaryIO, size: int) -> bytes:
    """Read `size` bytes, or fewer only at the end of the stream."""
    data = bytearray()
    while len(data) < size and (part := stream.read(size - len(data))):
        data += part
    return bytes(data)


def _describe_failure(stderr: bytes, returncode: int) -> str:
    lines = [line.strip() for line in stderr.decode(errors="replace").splitlines() if line.strip()]
    # The usual case: a video recorded without sound.
    if any("matches no streams" in line for line in lines):
        return "no audio stream"
    return lines[0] if lines else f"ffmpeg exited with code {returncode}"
