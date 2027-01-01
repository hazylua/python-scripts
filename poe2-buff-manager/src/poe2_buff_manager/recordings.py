import wave
from pathlib import Path

import numpy as np

_QUIET_SHARE = 0.02
_LEAD_SECONDS = 0.03


def trim_start(path: Path) -> None:
    with wave.open(str(path), "rb") as file:
        format_ = file.getparams()
        content = file.readframes(format_.nframes)
    if format_.sampwidth != 2:
        return
    frames = np.frombuffer(content, "<i2").reshape(-1, format_.nchannels)
    loudness = np.abs(frames.astype(np.int32)).max(axis=1)
    heard = np.flatnonzero(loudness > loudness.max(initial=0) * _QUIET_SHARE)
    if heard.size == 0:
        return
    start = max(0, int(heard[0]) - round(_LEAD_SECONDS * format_.framerate))
    with wave.open(str(path), "wb") as file:
        file.setparams(format_)
        file.writeframes(frames[start:].tobytes())
