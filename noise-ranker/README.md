# noise-ranker

Ranks a folder of recordings (video or audio) by how loud the noise in them is, and prints level statistics per file and across the whole set. Built to find which recordings of a neighbor's noise capture it best.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and [ffmpeg](https://ffmpeg.org/download.html) on PATH.

```bash
cd noise-ranker
uv sync
```

## Usage

```bash
uv run noise-ranker ~/recordings
```

Pass any mix of files and folders. Folders are scanned recursively for common audio and video formats.

The ranking prints to the terminal, and the same data goes to `output/noise-report.csv` and `output/noise-report.json` (git ignores `output/`). Files that can't be read, such as videos without sound, are listed at the end.

| Option | What it does |
| --- | --- |
| `--sort leq\|l90\|l10\|lmax\|contrast` | Metric to rank by. Default `leq`. |
| `--weighting A\|C\|Z` | Frequency weighting. Default `A`. |
| `--tag-top N` | Label the loudest moments of the top N recordings with a sound classifier. See below. |
| `--jobs N` | Files decoded at once. Default: number of CPUs. |
| `--output DIR` | Where the CSV and JSON go. Default `./output`. |

## Reading the numbers

Levels are in **dBFS**: decibels relative to the loudest signal the file can hold. They're negative, and closer to 0 is louder. A 10 dB difference sounds about twice as loud.

| Column | Meaning | Use it to find |
| --- | --- | --- |
| Leq | Energy average over the whole recording | Recordings that are loud overall |
| L90 | Level exceeded 90% of the time | The steady background: a TV, a hum, music that never stops |
| L10 | Level exceeded 10% of the time | The loud parts: shouting, bangs, bass hits |
| Lmax | Loudest 125 ms | Single peaks. Also picks up bumps on the phone, so check by ear |
| L10-L90 | How far the loud parts stand above the background | Recordings where the noise clearly stands out |
| Loudest at | Start of the three loudest one-second moments, at least 10 s apart | Where to jump to when listening |

The summary under the table gives the mean, min and max of each column across all recordings. The mean is the plain average of the per-file values.

**Weighting.** A-weighting follows how people hear and is what noise rules usually ask for, but it discounts bass. If the problem is music or footsteps, also run with `--weighting C`, which keeps the low end.

**Comparing recordings.** dBFS is not dB SPL. The same noise reads differently on another phone, another app, or with the phone in another spot, so only compare absolute levels between recordings made the same way. L10-L90 holds up better across setups, since a change in gain shifts both numbers together.

## Getting recordings that capture the noise

Phones are tuned for voice calls. Automatic gain control and noise suppression squash exactly the background sound you want, which is likely why some recordings sound weaker than what you heard.

- Use a recorder app that can turn that processing off. Look for "raw", "unprocessed" or "measurement" mode. Video recording usually applies more processing than a plain audio recorder.
- Record to WAV or a high bitrate if the app lets you.
- Keep the phone still on a surface, always in the same spot, with the same app and settings. That keeps the recordings comparable and avoids handling noise.
- Stay quiet while recording. Your own voice near the mic is louder than anything through a wall.
- For numbers someone else will rely on, use a sound level meter, which reads real dB SPL. The NIOSH Sound Level Meter app on iPhone is free and reasonably accurate with the built-in mic. Check your local noise rules for how they want it measured (often LAeq over a period, and LAmax at night).
- Keep the original files untouched. Denoised or edited copies are fine for listening, but they're harder to defend as a record.

## Sound tagging (optional, ML)

The loudest moment in a file isn't always the neighbors. It can be you talking, the phone being moved, or a car outside. `--tag-top N` runs an [AudioSet](https://research.google.com/audioset/) classifier (the Audio Spectrogram Transformer, 527 everyday sound classes) on a 5-second clip around each loudest moment of the top N recordings, and prints the three likeliest labels, such as "Music, Bass drum" or "Speech, Shout".

```bash
uv sync --extra tagging
uv run noise-ranker ~/recordings --tag-top 20
```

The first run downloads the model (a few hundred MB) from Hugging Face. On Linux the default PyTorch install includes the CUDA libraries and takes several GB; a CPU-only build is enough here.

Other models worth trying if the labels don't fit:

- **CLAP** (`laion/clap-htsat-unfused` on Hugging Face) labels audio against text you write, such as "footsteps on the floor above" or "furniture being dragged". Useful when AudioSet's classes are too generic.
- **YAMNet** covers the same AudioSet classes in a much smaller model, if PyTorch is too heavy for your machine.

Source separation (Demucs) and denoisers (DeepFilterNet) can make a noise easier to hear, but they change the audio, so use them on copies only.

## Development

```bash
uv run pytest
uv run lint-imports
```

`lint-imports` checks that the modules only depend inward: `levels` (pure level math) imports nothing from the package, `media` (ffmpeg) and `tagging` (the model) sit above it, then `recordings`, `report` and the command line.
