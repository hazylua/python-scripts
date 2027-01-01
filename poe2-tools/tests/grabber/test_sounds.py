import io
import wave
from array import array

import pytest

from poe2_tools.grabber import sounds


@pytest.mark.parametrize("notes", [sounds.STARTED, sounds.STOPPED, sounds.COPIED])
def test_sounds_are_short_and_do_not_clip(notes):
    with wave.open(io.BytesIO(sounds.render_wav(notes))) as file:
        assert file.getnframes() / file.getframerate() < 1
        samples = array("h", file.readframes(file.getnframes()))
    assert 3000 < max(map(abs, samples)) < 20000
    assert abs(samples[-1]) < 20
