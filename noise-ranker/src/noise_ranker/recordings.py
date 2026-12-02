"""Measure the noise in recordings: decode each file's audio and compute its levels."""

from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from . import levels, media
from .levels import LevelStats, Moment, Weighting
from .tagging import Classifier

# Ten seconds per read. Must hold whole blocks, or samples at chunk edges get dropped.
CHUNK_SAMPLES = levels.BLOCK_SAMPLES * 80
# Audio around a loud moment handed to the classifier.
CLIP_SECONDS = 5.0


@dataclass(frozen=True)
class Measured:
    path: Path
    stats: LevelStats


@dataclass(frozen=True)
class Failed:
    path: Path
    reason: str


Measurement = Measured | Failed


def measure_recording(path: Path, weighting: Weighting) -> Measurement:
    """Decode the file's audio and compute its level statistics."""
    sos = levels.weighting_filter(weighting, levels.SAMPLE_RATE)
    state = levels.initial_filter_state(sos)
    energies: list[np.ndarray] = []
    try:
        for chunk in media.read_audio(path, levels.SAMPLE_RATE, CHUNK_SAMPLES):
            block_energies, state = levels.weighted_block_energies(sos, chunk, state)
            energies.append(block_energies)
    except media.AudioReadError as error:
        return Failed(path, str(error))
    all_energies = np.concatenate(energies) if energies else np.empty(0)
    if all_energies.size == 0:
        return Failed(path, f"audio is empty or shorter than {levels.BLOCK_SECONDS} s")
    return Measured(path, levels.level_stats(all_energies))


def measure_recordings(
    paths: Sequence[Path], weighting: Weighting, jobs: int
) -> Iterator[Measurement]:
    """Measure files in parallel and yield each result as soon as it's done.

    Results come in completion order, not in the order of `paths`.
    """
    # Threads are enough: most of the work is decoding, which runs in the ffmpeg
    # processes.
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(measure_recording, path, weighting) for path in paths]
        for future in as_completed(futures):
            yield future.result()


def tag_moments(measured: Measured, classifier: Classifier) -> Measured:
    """Label what each of the recording's loudest moments sounds like.

    A moment whose audio can't be read again keeps no labels; its levels stand.
    """
    moments = tuple(
        _tag_moment(measured.path, moment, classifier) for moment in measured.stats.loudest
    )
    return replace(measured, stats=replace(measured.stats, loudest=moments))


def _tag_moment(path: Path, moment: Moment, classifier: Classifier) -> Moment:
    middle = moment.start_s + levels.MOMENT_SECONDS / 2
    clip = media.Clip(start_s=max(0.0, middle - CLIP_SECONDS / 2), duration_s=CLIP_SECONDS)
    try:
        audio = media.read_clip(path, classifier.sample_rate, clip)
    except media.AudioReadError:
        return moment
    if audio.size == 0:
        return moment
    return replace(moment, labels=classifier.label(audio))
