"""Sound levels of decoded audio: frequency weighting, block levels and level statistics.

Pure functions: callers decode the audio and pass the samples in.

Levels are in dBFS, decibels relative to digital full scale: a full-scale square
wave reads 0 dBFS and a full-scale sine about -3 dBFS. They are not dB SPL. A
recording's dBFS depends on the phone, the app and its gain, so absolute levels
only compare fairly between recordings made the same way.
"""

from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from scipy import signal

SAMPLE_RATE = 48_000
BLOCK_SECONDS = 0.125  # the "fast" time weighting of sound level meters
BLOCK_SAMPLES = int(SAMPLE_RATE * BLOCK_SECONDS)
MOMENT_SECONDS = 1.0
MOMENT_COUNT = 3
MOMENT_GAP_SECONDS = 10.0  # loud moments closer than this count as the same event

_BLOCKS_PER_MOMENT = int(MOMENT_SECONDS / BLOCK_SECONDS)
_ENERGY_FLOOR = 1e-12  # -120 dBFS, so digital silence gives a number instead of -inf

# Pole frequencies in Hz of the analog A and C weighting curves (IEC 61672-1).
_F1, _F2, _F3, _F4 = 20.598997, 107.65265, 737.86223, 12194.217
_PASS_THROUGH = np.array([[1.0, 0.0, 0.0, 1.0, 0.0, 0.0]])


class Weighting(StrEnum):
    A = "A"  # follows human hearing at moderate levels; what noise rules usually ask for
    C = "C"  # close to flat; keeps the bass that A-weighting discounts (music, footsteps)
    Z = "Z"  # no weighting


@dataclass(frozen=True)
class Moment:
    """A one-second stretch of a recording."""

    start_s: float
    level: float
    labels: tuple[str, ...] = ()  # what it sounds like, when tagging ran


@dataclass(frozen=True)
class LevelStats:
    duration_s: float
    leq: float  # energy average over the whole recording
    l90: float  # level exceeded 90% of the time: the steady background
    l10: float  # level exceeded 10% of the time: the loud parts
    lmax: float  # loudest 125 ms block
    loudest: tuple[Moment, ...]  # loudest first

    @property
    def contrast(self) -> float:
        """How far the loud parts stand above the background, in dB.

        A fixed gain change moves every level by the same amount and leaves this
        unchanged, so it compares better than absolute levels across recordings
        made with different devices or settings.
        """
        return self.l10 - self.l90


def weighting_filter(weighting: Weighting, sample_rate: int) -> np.ndarray:
    """Second-order sections of a digital weighting filter with 0 dB gain at 1 kHz.

    Z gives a pass-through section so every weighting is applied the same way.
    """
    if weighting == Weighting.Z:
        return _PASS_THROUGH
    poles_hz = [_F1, _F1, _F4, _F4] + ([_F2, _F3] if weighting == Weighting.A else [])
    zeros = np.zeros(len(poles_hz) - 2)  # at DC: four for A, two for C
    poles = -2 * np.pi * np.array(poles_hz)
    z, p, k = signal.bilinear_zpk(zeros, poles, 1.0, sample_rate)
    at_1khz = np.exp(2j * np.pi * 1000 / sample_rate)
    gain_1khz = abs(k * np.prod(at_1khz - z) / np.prod(at_1khz - p))
    return signal.zpk2sos(z, p, k / gain_1khz)


def initial_filter_state(sos: np.ndarray) -> np.ndarray:
    """Filter state for the start of a stream: silence before the first sample."""
    return np.zeros((sos.shape[0], 2))


def weighted_block_energies(
    sos: np.ndarray, chunk: np.ndarray, state: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Weight one chunk of a stream and return the mean square of each whole block
    in it, plus the filter state to pass along with the next chunk.

    Chunks should hold a whole number of blocks: samples after the last whole
    block are dropped.
    """
    weighted, next_state = signal.sosfilt(sos, chunk, zi=state)
    block_count = len(weighted) // BLOCK_SAMPLES
    blocks = weighted[: block_count * BLOCK_SAMPLES].reshape(block_count, BLOCK_SAMPLES)
    return np.mean(np.square(blocks), axis=1), next_state


def level_stats(block_energies: np.ndarray) -> LevelStats:
    """Level statistics of a recording from its block energies.

    `block_energies` is the concatenated output of `weighted_block_energies`.
    Raises ValueError when it is empty.
    """
    if block_energies.size == 0:
        raise ValueError("level_stats needs at least one block")
    block_levels = _to_db(block_energies)
    return LevelStats(
        duration_s=block_energies.size * BLOCK_SECONDS,
        leq=float(_to_db(np.mean(block_energies))),
        l90=float(np.percentile(block_levels, 10)),
        l10=float(np.percentile(block_levels, 90)),
        lmax=float(np.max(block_levels)),
        loudest=_loudest_moments(_moment_levels(block_energies)),
    )


def _moment_levels(block_energies: np.ndarray) -> np.ndarray:
    """Level of each one-second stretch. The last one may be shorter."""
    starts = np.arange(0, block_energies.size, _BLOCKS_PER_MOMENT)
    sums = np.add.reduceat(block_energies, starts)
    counts = np.diff(np.append(starts, block_energies.size))
    return _to_db(sums / counts)


def _loudest_moments(moment_levels: np.ndarray) -> tuple[Moment, ...]:
    """The loudest moments, loudest first, each at least MOMENT_GAP_SECONDS away
    from the others so they point at separate events."""
    picked: list[Moment] = []
    for index in np.argsort(-moment_levels, kind="stable"):
        start_s = float(index) * MOMENT_SECONDS
        if all(abs(start_s - moment.start_s) >= MOMENT_GAP_SECONDS for moment in picked):
            picked.append(Moment(start_s, float(moment_levels[index])))
            if len(picked) == MOMENT_COUNT:
                break
    return tuple(picked)


def _to_db(energy):
    return 10 * np.log10(np.maximum(energy, _ENERGY_FLOOR))
