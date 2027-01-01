# python-scripts

Standalone Python scripts. Each folder is its own project with its own `pyproject.toml`, README and tests. Nothing is shared between folders.

| Script | What it does |
| --- | --- |
| [noise-ranker](noise-ranker/) | Ranks recordings by how loud their noise is and reports level statistics. |

## Private data

Some scripts run on personal files. Put their inputs in a `private/` folder and have them write to `output/`. Git ignores both names at any depth, plus common audio and video files (see `.gitignore`).

## License

[MIT](LICENSE). It covers every version of the repository, including commits made before the license file was added. The exception is `poe2-tools/self-qt`, which was here on 2027-01-01 and had its own noncommercial license.
