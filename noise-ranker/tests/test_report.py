import csv
import io
import json
from pathlib import Path

import pytest

from noise_ranker import report
from noise_ranker.levels import LevelStats, Moment, Weighting
from noise_ranker.recordings import Failed, Measured


def recording(name: str, leq: float, l90: float, l10: float, labels: tuple[str, ...] = ()) -> Measured:
    stats = LevelStats(
        duration_s=125.0, leq=leq, l90=l90, l10=l10, lmax=l10 + 5,
        loudest=(Moment(start_s=62.0, level=l10 + 3, labels=labels),),
    )
    return Measured(Path(name), stats)


QUIET = recording("quiet.mp4", leq=-50, l90=-55, l10=-45)
STEADY = recording("steady.m4a", leq=-30, l90=-32, l10=-28)
BURSTY = recording("bursty.mov", leq=-35, l90=-60, l10=-20, labels=("Music", "Bass drum"))
BROKEN = Failed(Path("broken.mp4"), "no audio stream")


def make_report(*ranked: Measured) -> report.Report:
    return report.Report(Weighting.A, "leq", ranked, (BROKEN,))


@pytest.mark.parametrize(
    ("sort_by", "expected"),
    [
        ("leq", [STEADY, BURSTY, QUIET]),
        ("l90", [STEADY, QUIET, BURSTY]),
        ("contrast", [BURSTY, QUIET, STEADY]),
    ],
)
def test_rank_puts_the_highest_value_first(sort_by, expected):
    assert report.rank([QUIET, STEADY, BURSTY], sort_by) == expected


def test_summary_gives_mean_min_and_max_across_recordings():
    leq = report.summarize([QUIET, STEADY, BURSTY])["leq"]
    assert (leq.min, leq.max) == (-50, -30)
    assert leq.mean == pytest.approx(-115 / 3)


def test_summary_of_no_recordings_is_empty():
    assert report.summarize([]) == {}


def test_table_lists_recordings_summary_and_failures():
    table = report.render_table(make_report(STEADY, BURSTY))
    assert table.index("steady.m4a") < table.index("bursty.mov")
    assert "2:05" in table  # duration
    assert "1:02" in table  # loudest moment
    assert "sounds like Music, Bass drum" in table
    assert "Summary over 2 recording(s)" in table
    assert "broken.mp4: no audio stream" in table


def test_table_with_only_failures_still_lists_them():
    table = report.render_table(make_report())
    assert "Summary" not in table
    assert "broken.mp4: no audio stream" in table


def test_csv_has_a_header_and_one_row_per_recording():
    rows = list(csv.reader(io.StringIO(report.render_csv(make_report(STEADY, BURSTY)))))
    assert rows[0][:4] == ["rank", "path", "duration_s", "leq"]
    assert [row[1] for row in rows[1:]] == ["steady.m4a", "bursty.mov"]
    assert rows[2][-1] == "Music, Bass drum"


def test_json_holds_recordings_summary_and_failures():
    data = json.loads(report.render_json(make_report(STEADY, QUIET)))
    assert [r["path"] for r in data["recordings"]] == ["steady.m4a", "quiet.mp4"]
    assert data["recordings"][0]["loudest_moments"][0]["at"] == "1:02"
    assert data["summary"]["leq"] == {"mean": -40.0, "min": -50, "max": -30}
    assert data["failed"] == [{"path": "broken.mp4", "reason": "no audio stream"}]
