import numpy as np
import pytest

from noise_ranker import levels
from noise_ranker.levels import Weighting

RATE = levels.SAMPLE_RATE


def sine(frequency: float, amplitude: float, seconds: float) -> np.ndarray:
    t = np.arange(round(RATE * seconds)) / RATE
    return amplitude * np.sin(2 * np.pi * frequency * t)


def stats_of(samples: np.ndarray, weighting: Weighting = Weighting.Z) -> levels.LevelStats:
    sos = levels.weighting_filter(weighting, RATE)
    energies, _ = levels.weighted_block_energies(sos, samples, levels.initial_filter_state(sos))
    return levels.level_stats(energies)


def gain_db(sos: np.ndarray, frequency: float) -> float:
    z_inv = np.exp(-2j * np.pi * frequency / RATE)
    response = np.prod(
        [(b0 + b1 * z_inv + b2 * z_inv**2) / (a0 + a1 * z_inv + a2 * z_inv**2) for b0, b1, b2, a0, a1, a2 in sos]
    )
    return 20 * np.log10(abs(response))


def test_half_scale_sine_reads_minus_9_dbfs():
    # The mean square of a sine is amplitude² / 2.
    assert stats_of(sine(1000, 0.5, 2)).leq == pytest.approx(10 * np.log10(0.125), abs=0.01)


@pytest.mark.parametrize(
    ("weighting", "frequency", "expected_db"),
    [
        # IEC 61672-1 table values
        (Weighting.A, 1000, 0.0),
        (Weighting.A, 100, -19.1),
        (Weighting.A, 31.5, -39.4),
        (Weighting.C, 1000, 0.0),
        (Weighting.C, 31.5, -3.0),
        (Weighting.Z, 31.5, 0.0),
    ],
)
def test_weighting_filter_follows_the_standard_curve(weighting, frequency, expected_db):
    sos = levels.weighting_filter(weighting, RATE)
    assert gain_db(sos, frequency) == pytest.approx(expected_db, abs=0.15)


def test_a_weighting_leaves_1khz_level_unchanged():
    # l10 skips the first block, where the filter is still settling.
    assert stats_of(sine(1000, 0.5, 4), Weighting.A).l10 == pytest.approx(10 * np.log10(0.125), abs=0.05)


def test_filter_state_carries_across_chunks():
    samples = sine(100, 0.5, 2)
    sos = levels.weighting_filter(Weighting.A, RATE)
    whole, _ = levels.weighted_block_energies(sos, samples, levels.initial_filter_state(sos))
    split = levels.BLOCK_SAMPLES * 5
    first, state = levels.weighted_block_energies(sos, samples[:split], levels.initial_filter_state(sos))
    second, _ = levels.weighted_block_energies(sos, samples[split:], state)
    np.testing.assert_allclose(np.concatenate([first, second]), whole)


def test_partial_block_at_the_end_is_dropped():
    samples = np.ones(levels.BLOCK_SAMPLES * 2 + levels.BLOCK_SAMPLES // 2)
    sos = levels.weighting_filter(Weighting.Z, RATE)
    energies, _ = levels.weighted_block_energies(sos, samples, levels.initial_filter_state(sos))
    assert energies.size == 2


def test_digital_silence_gives_a_finite_level():
    assert stats_of(np.zeros(RATE)).leq == pytest.approx(-120.0)


def test_percentiles_separate_the_background_from_a_loud_burst():
    samples = sine(1000, 0.01, 30)
    samples[20 * RATE : 21 * RATE] = sine(1000, 0.5, 1)
    stats = stats_of(samples)
    assert stats.duration_s == pytest.approx(30.0)
    assert stats.l90 == pytest.approx(10 * np.log10(0.01**2 / 2), abs=0.01)
    assert stats.lmax == pytest.approx(10 * np.log10(0.5**2 / 2), abs=0.01)
    assert stats.contrast == pytest.approx(stats.l10 - stats.l90)
    assert stats.loudest[0].start_s == 20.0


def test_loudest_moments_are_separate_events():
    samples = sine(1000, 0.01, 60)
    for start, amplitude in [(5, 0.5), (8, 0.4), (40, 0.3)]:
        samples[start * RATE : (start + 1) * RATE] = sine(1000, amplitude, 1)
    starts = [moment.start_s for moment in stats_of(samples).loudest]
    # 8 s is louder than 40 s but within the gap of the louder moment at 5 s.
    assert starts[:2] == [5.0, 40.0]
    assert len(starts) == levels.MOMENT_COUNT


def test_short_recording_has_fewer_moments():
    assert len(stats_of(sine(1000, 0.5, 3)).loudest) == 1


def test_level_stats_rejects_empty_input():
    with pytest.raises(ValueError):
        levels.level_stats(np.empty(0))
