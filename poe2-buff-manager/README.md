# poe2-buff-manager

Gives each Path of Exile 2 buff you pick its own short tune. You hear it high when the buff starts and low when it runs out. Windows only.

1. Hover over a buff's icon in the game until its name shows, and press F6. The game doesn't get F6 while the program runs.
2. You hear a tick, then the buff's tune twice: first the way it sounds when the buff starts, then the way it sounds when it runs out.
3. From then on, you hear the tune about half a second after the icon appears or disappears.

If you hear two low knocks instead, there was no buff icon under the cursor.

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
| `--listen` | Plays the tunes of all your buffs, showing each name, then exits. |

## Your buffs

Each buff is a picture in `output/buffs/`, and its file name is the buff's name. You can change them while the program runs:

- If it read the name wrong, rename the file. The tune stays the same.
- To stop hearing about a buff, delete its file.

If it can't read a name at all, it calls the buff "Buff 1" until you rename it. `output/last-capture.png` shows the part of the screen it tried to read.

Add your buffs again if you change the game's resolution, because the icons change size with it. They keep their tunes.

There are 24 tunes, and the first ones are the easiest to tell apart. If you add more than 24 buffs, some share a tune.

## What it can't tell

It looks for the icon in the top left of the game, so if something covers it there, you'll hear the low tune while the buff is still on. It stays quiet on loading screens and while another window is active.

It only looks at the screen. It never sends keys to the game or reads its memory.

## Development

```bash
uv run pytest
uv run lint-imports
```
