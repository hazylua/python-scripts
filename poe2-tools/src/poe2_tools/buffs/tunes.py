import io
import wave
from collections.abc import Collection
from dataclasses import dataclass

import numpy as np

_RATE = 48000
_BEAT = 0.08
_LOW, _HIGH = 293.66, 587.33
_START_LEVEL, _END_LEVEL = 0.13, 0.19
_BEND = 2


@dataclass(frozen=True)
class Tune:
    beats: tuple[int, ...]
    semitones: tuple[int, ...]


TUNES = (
    Tune((0, 1, 2), (0, 4, 7)),
    Tune((0, 2, 3, 4), (9, 0, 0, 9)),
    Tune((0, 1, 3, 4), (12, 12, 12, 4)),
    Tune((0, 1, 3, 4), (4, 0, 0, 0)),
    Tune((0, 2, 3, 4), (7, 12, 9, 0)),
    Tune((0, 2, 4), (12, 4, 2)),
    Tune((0, 1, 3, 4), (9, 4, 12, 12)),
    Tune((0, 2, 3, 4), (2, 9, 0, 4)),
    Tune((0, 2, 3), (12, 7, 12)),
    Tune((0, 2, 3, 4), (0, 0, 9, 12)),
    Tune((0, 1, 3, 4), (4, 7, 2, 7)),
    Tune((0, 1, 2, 4), (7, 9, 12, 9)),
    Tune((0, 1, 2, 4), (9, 4, 0, 4)),
    Tune((0, 1, 2, 3), (7, 12, 9, 2)),
    Tune((0, 2, 4), (0, 2, 7)),
    Tune((0, 1, 3, 4), (4, 12, 7, 12)),
    Tune((0, 2, 4), (7, 4, 12)),
    Tune((0, 1, 3), (9, 0, 7)),
    Tune((0, 1, 3, 4), (12, 7, 4, 0)),
    Tune((0, 2, 4), (4, 2, 0)),
    Tune((0, 2, 3, 4), (4, 12, 7, 9)),
    Tune((0, 2, 3, 4), (12, 12, 4, 7)),
    Tune((0, 2, 3, 4), (9, 4, 12, 4)),
    Tune((0, 1, 3, 4), (2, 4, 12, 4)),
)


def pick_free(used: Collection[int]) -> int:
    counts = [0] * len(TUNES)
    for number in used:
        counts[number] += 1
    return counts.index(min(counts))


def render_start(tune: Tune) -> bytes:
    return _to_wav(_render(tune, _HIGH, _START_LEVEL, _BEND))


def render_end(tune: Tune) -> bytes:
    return _to_wav(_render(tune, _LOW, _END_LEVEL, -_BEND))


def render_introduction(tune: Tune) -> bytes:
    pause = np.zeros(round(0.15 * _RATE))
    start, end = _render(tune, _HIGH, _START_LEVEL, _BEND), _render(tune, _LOW, _END_LEVEL, -_BEND)
    return _to_wav(np.concatenate([start, pause, end]))


def render_tick() -> bytes:
    return _to_wav(_pluck(880.0, 0.09, 0.03))


def render_refusal() -> bytes:
    knock = _pluck(196.0, 0.2, 0.04)
    return _to_wav(np.concatenate([knock[: round(0.12 * _RATE)], knock]))


def _render(tune: Tune, root: float, level: float, bend: float) -> np.ndarray:
    last = len(tune.beats) - 1
    notes = []
    for index, (beat, semitone) in enumerate(zip(tune.beats, tune.semitones, strict=True)):
        pitch = root * 2 ** (semitone / 12)
        note = _pluck(pitch, level, 0.11, bend) if index == last else _pluck(pitch, level, 0.08)
        notes.append((round(beat * _BEAT * _RATE), note))
    samples = np.zeros(max(start + len(note) for start, note in notes))
    for start, note in notes:
        samples[start : start + len(note)] += note
    return samples


def _pluck(pitch: float, level: float, decay: float, bend: float = 0) -> np.ndarray:
    attack, glide = 0.025, 0.07
    times = np.arange(round(decay * 6 * _RATE)) / _RATE
    semitones = bend * (1 - np.exp(-times / glide))
    phase = np.cumsum(2 * np.pi * pitch * 2 ** (semitones / 12) / _RATE)
    envelope = level * np.sin(np.pi / 2 * np.minimum(1, times / attack)) ** 2 * np.exp(-times / decay)
    return envelope * (np.sin(phase) + 0.06 * np.sin(2 * phase))


def _to_wav(samples: np.ndarray) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(_RATE)
        out.writeframes((samples * 32767).astype("<i2").tobytes())
    return file.getvalue()
