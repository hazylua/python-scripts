import shutil
import subprocess
import wave

import numpy as np
import pytest

from noise_ranker import recordings
from noise_ranker.levels import Weighting
from noise_ranker.tagging import Classifier

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")

RATE = 48_000


def sine(frequency: float, amplitude: float, seconds: float) -> np.ndarray:
    t = np.arange(round(RATE * seconds)) / RATE
    return amplitude * np.sin(2 * np.pi * frequency * t)


def write_wav(path, samples):
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((samples * 32767).astype("<i2").tobytes())
    return path


def test_measures_a_wav_file(tmp_path):
    path = write_wav(tmp_path / "tone.wav", sine(1000, 0.5, 3))
    result = recordings.measure_recording(path, Weighting.Z)
    assert isinstance(result, recordings.Measured)
    assert result.stats.duration_s == pytest.approx(3.0)
    assert result.stats.leq == pytest.approx(10 * np.log10(0.125), abs=0.05)


def test_reports_a_video_without_audio(tmp_path):
    path = tmp_path / "silent.mp4"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
         "-i", "color=black:size=64x64:duration=1", "-c:v", "mpeg4", str(path)],
        check=True,
    )
    assert recordings.measure_recording(path, Weighting.A) == recordings.Failed(path, "no audio stream")


def test_reports_an_unreadable_file(tmp_path):
    path = tmp_path / "broken.mp4"
    path.write_bytes(b"not a video")
    assert isinstance(recordings.measure_recording(path, Weighting.A), recordings.Failed)


def test_measure_recordings_returns_one_result_per_file(tmp_path):
    paths = [write_wav(tmp_path / f"{i}.wav", sine(1000, 0.1, 1)) for i in range(3)]
    results = list(recordings.measure_recordings(paths, Weighting.A, jobs=2))
    assert sorted(result.path for result in results) == sorted(paths)


def test_tag_moments_labels_each_loudest_moment(tmp_path):
    samples = sine(1000, 0.01, 30)
    samples[5 * RATE : 6 * RATE] = sine(1000, 0.5, 1)
    measured = recordings.measure_recording(write_wav(tmp_path / "burst.wav", samples), Weighting.Z)
    clip_sizes = []

    def label(audio):
        clip_sizes.append(audio.size)
        return ("Music",)

    tagged = recordings.tag_moments(measured, Classifier(sample_rate=16_000, label=label))

    assert all(moment.labels == ("Music",) for moment in tagged.stats.loudest)
    assert tagged.stats.loudest[0].start_s == 5.0
    # A 5 s clip centered on the moment, give or take the resampler's edges.
    assert clip_sizes[0] == pytest.approx(recordings.CLIP_SECONDS * 16_000, abs=160)
