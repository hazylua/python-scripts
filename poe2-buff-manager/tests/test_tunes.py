import io
import wave
from itertools import combinations

import numpy as np
import pytest

from poe2_buff_manager import tunes


def decode(sound):
    with wave.open(io.BytesIO(sound)) as file:
        return np.frombuffer(file.readframes(file.getnframes()), "<i2").astype(float), file.getframerate()


def main_pitch(sound):
    samples, rate = decode(sound)
    spectrum = np.abs(np.fft.rfft(samples))
    frequencies = np.fft.rfftfreq(len(samples), 1 / rate)
    return np.average(frequencies, weights=spectrum**2)


@pytest.mark.parametrize("tune", tunes.TUNES)
def test_sounds_are_short_and_do_not_clip(tune):
    for sound in (tunes.render_start(tune), tunes.render_end(tune)):
        samples, rate = decode(sound)
        assert len(samples) / rate < 0.95
        assert 3000 < np.abs(samples).max() < 24000


@pytest.mark.parametrize("tune", tunes.TUNES)
def test_starting_is_clearly_higher_than_ending(tune):
    assert main_pitch(tunes.render_start(tune)) > 1.8 * main_pitch(tunes.render_end(tune))


def test_tunes_with_the_same_rhythm_have_different_melodies():
    for one, other in combinations(tunes.TUNES, 2):
        if one.beats == other.beats:
            changed = [abs(a - b) for a, b in zip(one.semitones, other.semitones, strict=True)]
            assert sum(changed) >= 10


def test_reuses_the_least_used_tune_once_all_are_taken():
    everything = list(range(len(tunes.TUNES)))
    assert tunes.pick_free([]) == 0
    assert tunes.pick_free([0, 2]) == 1
    assert tunes.pick_free([*everything, 0, 1]) == 2
