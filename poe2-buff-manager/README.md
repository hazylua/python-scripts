# poe2-buff-manager

Says "Onslaught out" when Onslaught runs out in Path of Exile 2, and does the same for any other buff you pick. Windows only.

1. Hover over a buff's icon in the game until its name shows, and press F6. The game doesn't get F6 while the program runs.
2. You hear a beep, then the name it read: "Onslaught added".
3. From then on, you hear "Onslaught out" about half a second after the icon disappears.

You only add a buff once. It's remembered the next time you start the program.

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```bash
cd poe2-buff-manager
uv sync
uv run poe2-buff-manager
```

Keep its window open while you play, and close it when you're done.

| Option | What it does |
| --- | --- |
| `--key F5` | Uses another key, F1 to F24. |
| `--output DIR` | Keeps the buffs in another folder. |
| `--voice-script FILE` | Records the alerts with your own PowerShell script. See [Another voice](#another-voice). |

## Your buffs

Each buff is a picture in `output/buffs/`, and its file name is what you hear. You can change them while the program runs:

- If it read the name wrong, rename the file.
- To stop hearing about a buff, delete its file.

If it can't read a name at all, it calls the buff "Buff 1" until you rename it. `output/last-capture.png` shows the part of the screen it tried to read.

Add your buffs again if you change the game's resolution, because the icons change size with it.

## What it can't tell

It looks for the icon in the top left of the game, so if something covers it there, you'll hear "out" while the buff is still on. It stays quiet on loading screens and while another window is active.

It only looks at the screen. It never sends keys to the game or reads its memory.

## Another voice

Alerts use the female voice that comes with Windows. To use another one, write a PowerShell script that takes `-Text` and `-Output` and saves the text as a WAV file at that path. Then start the program with `--voice-script FILE`.

Each alert is recorded once and kept in `output/voices/`, so delete that folder if you change the script. The Windows voice fills in until a recording is ready, and it always says "added" and "No buff here".

## Development

```bash
uv run pytest
uv run lint-imports
```
