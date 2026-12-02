"""Command line: measure recordings, print the ranking and write the reports."""

import argparse
import os
import sys
from pathlib import Path

from . import media, recordings, report, tagging
from .levels import Weighting

CSV_NAME = "noise-report.csv"
JSON_NAME = "noise-report.json"


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    missing = [path for path in args.paths if not path.exists()]
    if missing:
        return _fail("Not found: " + ", ".join(map(str, missing)))
    if not media.is_ffmpeg_installed():
        return _fail("ffmpeg is not on PATH. Install it (https://ffmpeg.org/download.html) and try again.")

    classifier = None
    if args.tag_top:
        # Loaded before measuring so a missing extra fails right away, not after a long run.
        print("Loading the sound classifier...", file=sys.stderr)
        try:
            classifier = tagging.load_classifier()
        except ImportError:
            return _fail("--tag-top needs the tagging extra. Install it with: uv sync --extra tagging")

    files = media.find_media_files(args.paths)
    if not files:
        return _fail("No media files found.")

    measurements = _measure_all(files, args.weighting, args.jobs)
    ranked = report.rank(
        [m for m in measurements if isinstance(m, recordings.Measured)], args.sort
    )
    failed = sorted(
        (m for m in measurements if isinstance(m, recordings.Failed)), key=lambda f: str(f.path)
    )
    if classifier:
        ranked = _tag_top(ranked, classifier, args.tag_top)

    noise_report = report.Report(args.weighting, args.sort, tuple(ranked), tuple(failed))
    print(report.render_table(noise_report))
    _write_reports(noise_report, args.output)
    return 0 if ranked else 1


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="noise-ranker",
        description="Rank recordings by how loud their noise is and report level statistics.",
    )
    parser.add_argument(
        "paths", nargs="+", type=Path, metavar="PATH",
        help="media file or folder; folders are scanned recursively",
    )
    parser.add_argument(
        "--sort", choices=[metric.key for metric in report.METRICS], default="leq",
        help="what to rank by: leq = average level (default), l90 = steady background, "
        "l10 = loud parts, lmax = loudest instant, "
        "contrast = how far the loud parts stand above the background",
    )
    parser.add_argument(
        "--weighting", type=Weighting, choices=list(Weighting), default=Weighting.A,
        help="A follows human hearing (default), C keeps bass such as music and footsteps, "
        "Z is unweighted",
    )
    parser.add_argument(
        "--jobs", type=int, default=os.cpu_count() or 1,
        help="files to decode at once (default: number of CPUs)",
    )
    parser.add_argument(
        "--output", type=Path, default=Path("output"),
        help="folder for the CSV and JSON reports (default: ./output)",
    )
    parser.add_argument(
        "--tag-top", type=int, default=0, metavar="N",
        help="label the loudest moments of the top N recordings with a sound classifier "
        "(needs the tagging extra)",
    )
    return parser.parse_args(argv)


def _measure_all(
    files: list[Path], weighting: Weighting, jobs: int
) -> list[recordings.Measurement]:
    results: list[recordings.Measurement] = []
    for result in recordings.measure_recordings(files, weighting, jobs):
        results.append(result)
        print(f"\rMeasured {len(results)}/{len(files)}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    return results


def _tag_top(
    ranked: list[recordings.Measured], classifier: tagging.Classifier, count: int
) -> list[recordings.Measured]:
    top = ranked[:count]
    tagged = []
    for recording in top:
        tagged.append(recordings.tag_moments(recording, classifier))
        print(f"\rTagged {len(tagged)}/{len(top)}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    return tagged + ranked[count:]


def _write_reports(noise_report: report.Report, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    csv_path, json_path = folder / CSV_NAME, folder / JSON_NAME
    # utf-8-sig so Excel reads accented file names correctly.
    csv_path.write_text(report.render_csv(noise_report), encoding="utf-8-sig")
    json_path.write_text(report.render_json(noise_report), encoding="utf-8")
    print(f"\nReports written to {csv_path} and {json_path}", file=sys.stderr)


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
