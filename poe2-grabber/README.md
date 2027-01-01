# poe2-grabber

Collects the Path of Exile 2 items you copy into one list you can paste to Claude. Windows only.

1. Press F7 in the game. You hear three rising notes, and it's collecting. The game doesn't get F7 while the program runs.
2. Point at each item you want and press Ctrl+C. You hear a short tick for each one.
3. Press F7 again. You hear them fall, and the list is on your clipboard, ready to paste.

Each list is also saved in `output/`, and the file is updated with every item, so you don't lose your items if the window closes halfway.

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```bash
cd poe2-grabber
uv sync
uv run poe2-grabber
```

Keep its window open while you play, and close it when you're done.

| Option | What it does |
| --- | --- |
| `--key F6` | Uses another key, F1 to F24. |
| `--output DIR` | Saves the lists in another folder. |

## The list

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

The program never sends keys to the game or reads its memory.

## Development

```bash
uv run pytest
uv run lint-imports
```
