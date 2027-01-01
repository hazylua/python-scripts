import wave

import numpy as np
import pytest

from poe2_buff_manager.recordings import trim_start

RATE = 24000


def record(path, *parts):
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(np.concatenate(parts).astype("<i2").tobytes())


def seconds_of(path):
    with wave.open(str(path)) as file:
        return file.getnframes() / file.getframerate()


def hum(seconds, level):
    return level * np.sin(np.arange(round(seconds * RATE)) / 5)


def test_cuts_the_silence_before_the_voice(tmp_path):
    record(tmp_path / "out.wav", hum(0.7, 20), hum(0.9, 9000))
    trim_start(tmp_path / "out.wav")
    assert seconds_of(tmp_path / "out.wav") == pytest.approx(0.93, abs=0.01)


@pytest.mark.parametrize("parts", [[hum(0.5, 0)], [hum(0.5, 9000)], [np.array([])]])
def test_keeps_recordings_with_nothing_to_cut(tmp_path, parts):
    record(tmp_path / "out.wav", *parts)
    before = seconds_of(tmp_path / "out.wav")
    trim_start(tmp_path / "out.wav")
    assert seconds_of(tmp_path / "out.wav") == before
