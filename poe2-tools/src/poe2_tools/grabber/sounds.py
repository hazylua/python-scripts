import io
import math
import wave
from array import array
from dataclasses import dataclass

_RATE = 48000


@dataclass(frozen=True)
class Note:
    at: float
    pitch: float
    level: float
    decay: float


STARTED = (Note(0, 440.00, 0.24, 0.07), Note(0.09, 659.26, 0.24, 0.07), Note(0.18, 880.00, 0.24, 0.09))
STOPPED = (Note(0, 880.00, 0.24, 0.07), Note(0.09, 659.26, 0.24, 0.07), Note(0.18, 440.00, 0.28, 0.09))
COPIED = (Note(0, 1318.51, 0.2, 0.03),)


def render_wav(notes: tuple[Note, ...]) -> bytes:
    seconds = max(note.at + note.decay * 7 for note in notes)
    samples = [0.0] * round(seconds * _RATE)
    for note in notes:
        _add_pluck(samples, note)
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(_RATE)
        out.writeframes(array("h", (round(32767 * sample) for sample in samples)).tobytes())
    return file.getvalue()


def _add_pluck(samples: list[float], note: Note, attack: float = 0.012) -> None:
    start = round(note.at * _RATE)
    for index in range(start, len(samples)):
        t = (index - start) / _RATE
        envelope = note.level * min(1, t / attack) * math.exp(-t / note.decay)
        phase = 2 * math.pi * note.pitch * t
        samples[index] += envelope * (math.sin(phase) + 0.2 * math.sin(2 * phase))
