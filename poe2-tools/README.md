# PoE2 tools

Runs the Path of Exile 2 tools in one window, with an icon next to the clock instead of a terminal for each tool. Windows only.

| Tool | Key | What it does |
| --- | --- | --- |
| [Item grabber](#item-grabber) | F7 | Collects the items you copy into one list you can paste to Claude. |
| [Buff manager](#buff-manager) | F6 | Plays a tune when a buff starts or runs out. |

Pick a tool in the sidebar to see what it has collected. The dot beside its name shows that it's on, or turns red when something went wrong.

The power button turns a tool on or off, and the list beside it picks another key. While a tool is on, the game doesn't get its key.

Drag the window from any empty part of it. The X hides it, and the tools keep running. Click the icon next to the clock to open it again, or right-click that icon and pick Quit to stop everything.

The tools look at the screen and the clipboard. They never send keys to the game or read its memory.

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```bash
cd poe2-tools
uv sync
uv run poe2-tools
```

To start it without a terminal, make a shortcut to `.venv\Scripts\poe2-tools.exe` and set "Start in" to the `poe2-tools` folder.

Everything is saved in `output/`, with one folder per tool. `--output DIR` uses another folder.

If you used `poe2-grabber` or `poe2-buff-manager` before, copy the contents of their `output/` folders to `output/item-grabber/` and `output/buff-manager/`.

## Item grabber

1. Press F7 in the game. You hear three rising notes, and it's collecting.
2. Point at each item you want and press Ctrl+C. You hear a short tick for each one, and it shows up in the window.
3. Press F7 again. You hear three falling notes, and the list is on your clipboard, ready to paste.

Each list is also saved as a file, updated with every item, so you don't lose your items if the program stops halfway. Turning the grabber off or quitting finishes the list too.

Items are grouped by class and numbered in the order you copied them, so you can tell Claude "the first one is what I'm wearing". Each item keeps every line the game copied:

```markdown
# Path of Exile 2: 2 items

Items are numbered in the order I copied them.

## Sceptres

### 1. Kraken Blow, Shrine Sceptre (Rare)

- Spirit: 100

- Requires: Level 66, 46 Str, 117 Int
```

An item copied twice is listed once. Anything you copy that isn't an item is left out.

## Buff manager

1. Hover over a buff's icon in the game until its name shows, and press F6.
2. You hear a tick, then the buff's tune twice: first the way it sounds when the buff starts, then the way it sounds when it runs out.
3. From then on, you hear the tune about half a second after the icon appears or disappears.

If you hear two low knocks instead, there was no buff icon under the cursor.

The window shows the icons of your buffs, and they light up while the buff is on.

You only add a buff once. It's remembered the next time you start the program. The note button, "Play tunes", plays the tunes of all your buffs, showing each name.

The folder button, "Open buffs", opens a folder with a picture of each buff, named after it. You can change them while the program runs:

- If it read the name wrong, rename the file. The tune stays the same.
- To stop hearing about a buff, delete its file.

If it can't read a name at all, it calls the buff "Buff 1" until you rename it. `output/buff-manager/last-capture.png` shows the part of the screen it tried to read.

Add your buffs again if you change the game's resolution, because the icons change size with it. A buff keeps its tune if its file still has the name the game shows.

There are 24 tunes, and the first ones are the easiest to tell apart. If you add more than 24 buffs, some share a tune.

It looks for the icon in the top left of the game, so if something covers it there, you'll hear the low tune while the buff is still on. It stays quiet on loading screens and while another window is active.

## Adding a tool

1. Make a folder next to `src/poe2_tools/grabber/` with a `Tool` in it (`src/poe2_tools/shared/tool.py`): its name, key, buttons, the text to show while it has nothing to list, and a `run` function.
2. `run` gets a stream of events: `"key"` when its key is pressed, and `"tick"` every `tick_ms`. It returns when the stream ends, which is when the tool is turned off. `workbench.show_entries` fills the window: entries with a picture become tiles, and the others a numbered list.
3. Add the `Tool` to `src/poe2_tools/app/tools.py`, and its text to `src/poe2_tools/locales/en.json`.

Each tool runs on its own thread, so if one fails, the others keep going. The error goes to `output/errors.log`.

## Development

```bash
uv run pytest
uv run lint-imports
```

The window is drawn with [self-qt](self-qt/), SELF for Qt. It has its own noncommercial license.
