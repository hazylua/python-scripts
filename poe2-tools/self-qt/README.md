# self-qt

SELF, hazylua's design system, for [Qt](https://doc.qt.io/qtforpython-6/) in Python. It depends only on PySide6 and knows nothing about the app that uses it.

```python
import self_qt

self_qt.install(app)  # once, after creating the QApplication

window = self_qt.Window("Notes", width=520)
window.column.addWidget(self_qt.TopBar("notes"))
body = self_qt.add_section(window, "Sync", [self_qt.Switch("Sync", is_on=True)])
body.addWidget(self_qt.Button("Sync now"))
```

- `tokens` has SELF's colors for light and dark, and its sizes.
- `theme` loads the font and follows the system's choice of light or dark, also while the app is open.
- `widgets` has `Window`, which draws the keyboard's focus ring, `TopBar` with the wordmark, `add_section` for a titled part of the sheet, `Switch`, `Select`, the secondary `Button`, `StatusLine` (a Dot with its word) and `Text`. More are added when an app needs them.

## Update to a new SELF version

```bash
python tools/update.py path/to/designs/systems/self
```

This writes `src/self_qt/tokens.py`, `src/self_qt/wordmark.json` and `DESIGN_SYSTEM_VERSION` from SELF's files, with the colors of its default theme, Plum and sky. Changes to components are in SELF's changelog and have to be applied to the widgets by hand.

## Differences from SELF

- The top bar is opaque. Qt can't blur what is behind it.
- The wordmark isn't a link, so its underscore shows only under the pointer.
- Only the Switch changes smoothly. Hovered borders change at once.
- Text that wraps has Qt's own line height.

## License

Anyone may use, change and share this for free for noncommercial purposes. Selling it or using it commercially is not allowed. The terms are [PolyForm Noncommercial 1.0.0](LICENSE).

Companies can ask for a commercial license at [hazylua@proton.me](mailto:hazylua@proton.me).

The font, [IBM Plex Sans 3.006](src/self_qt/fonts/ibm-plex-sans/OFL.txt), has its own license, the SIL Open Font License 1.1. So do the wordmark's letters, which are outlines of [Familjen Grotesk](wordmark-LICENSE.txt).
