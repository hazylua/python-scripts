"""The noise report: ranking, summary across recordings, and its terminal, CSV and JSON forms."""

import csv
import io
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .levels import LevelStats, Weighting
from .recordings import Failed, Measured

_FILE_COLUMN_MAX = 48


@dataclass(frozen=True)
class Metric:
    key: str
    header: str
    value: Callable[[LevelStats], float]


METRICS = (
    Metric("leq", "Leq", lambda stats: stats.leq),
    Metric("l90", "L90", lambda stats: stats.l90),
    Metric("l10", "L10", lambda stats: stats.l10),
    Metric("lmax", "Lmax", lambda stats: stats.lmax),
    Metric("contrast", "L10-L90", lambda stats: stats.contrast),
)
_METRIC_BY_KEY = {metric.key: metric for metric in METRICS}


@dataclass(frozen=True)
class Spread:
    mean: float
    min: float
    max: float


@dataclass(frozen=True)
class Report:
    weighting: Weighting
    sorted_by: str  # a key of METRICS
    ranked: tuple[Measured, ...]
    failed: tuple[Failed, ...]


def rank(measured: Sequence[Measured], sort_by: str) -> list[Measured]:
    """Recordings from the highest to the lowest value of the `sort_by` metric."""
    value = _METRIC_BY_KEY[sort_by].value
    return sorted(measured, key=lambda recording: value(recording.stats), reverse=True)


def summarize(measured: Sequence[Measured]) -> dict[str, Spread]:
    """Mean, min and max of each metric across recordings, keyed by metric key.

    The mean is the plain average of the dB values, so each recording counts once
    whatever its length. Empty when there are no recordings.
    """
    if not measured:
        return {}
    return {
        metric.key: _spread([metric.value(recording.stats) for recording in measured])
        for metric in METRICS
    }


def render_table(report: Report) -> str:
    lines = [
        f"Ranked by {_METRIC_BY_KEY[report.sorted_by].header}. "
        f"Levels in dBFS, {_weighting_label(report.weighting)}; closer to 0 is louder.",
        "",
    ]
    if report.ranked:
        lines += _ranking_lines(report.ranked)
        lines += ["", *_summary_lines(summarize(report.ranked), len(report.ranked))]
    if report.failed:
        lines += ["", f"Could not read {len(report.failed)} file(s):"]
        lines += [f"  {failed.path}: {failed.reason}" for failed in report.failed]
    return "\n".join(lines)


def render_csv(report: Report) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        ["rank", "path", "duration_s", *(metric.key for metric in METRICS), "loudest_at", "loudest_labels"]
    )
    for rank_number, recording in enumerate(report.ranked, start=1):
        loudest = recording.stats.loudest
        writer.writerow(
            [
                rank_number,
                recording.path,
                round(recording.stats.duration_s, 1),
                *(_db(metric.value(recording.stats)) for metric in METRICS),
                " | ".join(_clock(moment.start_s) for moment in loudest),
                " | ".join(", ".join(moment.labels) for moment in loudest)
                if any(moment.labels for moment in loudest)
                else "",
            ]
        )
    return out.getvalue()


def render_json(report: Report) -> str:
    summary = summarize(report.ranked)
    data = {
        "unit": "dBFS",
        "weighting": report.weighting.value,
        "sorted_by": report.sorted_by,
        "summary": {
            "count": len(report.ranked),
            **{
                key: {"mean": _db(spread.mean), "min": _db(spread.min), "max": _db(spread.max)}
                for key, spread in summary.items()
            },
        },
        "recordings": [
            _recording_json(rank_number, recording)
            for rank_number, recording in enumerate(report.ranked, start=1)
        ],
        "failed": [{"path": str(failed.path), "reason": failed.reason} for failed in report.failed],
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _ranking_lines(ranked: Sequence[Measured]) -> list[str]:
    names = [_shorten(str(recording.path)) for recording in ranked]
    width = max(len("File"), *(len(name) for name in names))
    headers = "".join(f"{metric.header:>9}" for metric in METRICS)
    lines = [f"{'#':>4}  {'File':<{width}}  {'Length':>8}{headers}  Loudest at"]
    for rank_number, (recording, name) in enumerate(zip(ranked, names), start=1):
        stats = recording.stats
        values = "".join(f"{metric.value(stats):>9.1f}" for metric in METRICS)
        moments = ", ".join(_clock(moment.start_s) for moment in stats.loudest)
        lines.append(
            f"{rank_number:>4}  {name:<{width}}  {_clock(stats.duration_s):>8}{values}  {moments}"
        )
        lines += [
            f"{'':6}{_clock(moment.start_s):>8}  sounds like {', '.join(moment.labels)}"
            for moment in stats.loudest
            if moment.labels
        ]
    return lines


def _summary_lines(summary: dict[str, Spread], count: int) -> list[str]:
    lines = [f"Summary over {count} recording(s)", f"{'':<9}{'Mean':>9}{'Min':>9}{'Max':>9}"]
    for metric in METRICS:
        spread = summary[metric.key]
        lines.append(f"{metric.header:<9}{spread.mean:>9.1f}{spread.min:>9.1f}{spread.max:>9.1f}")
    return lines


def _recording_json(rank_number: int, recording: Measured) -> dict:
    stats = recording.stats
    return {
        "rank": rank_number,
        "path": str(recording.path),
        "duration_s": round(stats.duration_s, 1),
        **{metric.key: _db(metric.value(stats)) for metric in METRICS},
        "loudest_moments": [
            {"at": _clock(moment.start_s), "level": _db(moment.level), "labels": list(moment.labels)}
            for moment in stats.loudest
        ],
    }


def _spread(values: list[float]) -> Spread:
    return Spread(mean=sum(values) / len(values), min=min(values), max=max(values))


def _weighting_label(weighting: Weighting) -> str:
    return "unweighted" if weighting == Weighting.Z else f"{weighting}-weighted"


def _clock(seconds: float) -> str:
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def _shorten(text: str) -> str:
    # Keep the end of long paths: the file name tells recordings apart.
    return text if len(text) <= _FILE_COLUMN_MAX else "…" + text[-(_FILE_COLUMN_MAX - 1) :]


def _db(value: float) -> float:
    return round(value, 1)
