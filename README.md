# python-scripts

Standalone Python scripts. Each folder is its own project with its own `pyproject.toml`, README and tests. Nothing is shared between folders.

| Script | What it does |
| --- | --- |
| [noise-ranker](noise-ranker/) | Ranks recordings by how loud their noise is and reports level statistics. |
| [poe2-buff-manager](poe2-buff-manager/) | Plays a signature tune when a Path of Exile 2 buff starts or runs out. Windows only. |
| [poe2-grabber](poe2-grabber/) | Collects the Path of Exile 2 items you copy into one list for Claude. Windows only. |

## Private data

Some scripts run on personal files. Put their inputs in a `private/` folder and have them write to `output/`. Git ignores both names at any depth, plus common audio and video files (see `.gitignore`).

## License

[MIT](LICENSE). It covers every version of the repository, including commits made before the license file was added.
