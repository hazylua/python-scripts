# self-qt

SELF, hazylua's design system, for [Qt](https://doc.qt.io/qtforpython-6/) in Python. It depends only on PySide6 and knows nothing about the app that uses it.

```python
import self_qt

self_qt.install(app)  # once, after creating the QApplication

window = self_qt.WidgetWindow("Notes", "notes", close="Hide", width=460, height=336, sidebar=140)
window.sidebar.addWidget(self_qt.NavItem("Today"))
notes = self_qt.Entries("Today", when_empty="Notes you write show up here.")
window.sheet.addWidget(notes)
window.closed.connect(window.hide)
```

- `tokens` has SELF's colors for light and dark, and its sizes.
- `theme` loads the font and follows the system's choice of light or dark, also while the app is open.
- `WidgetWindow` is a small desktop widget: a rounded card without a title bar, with the wordmark, a close button, a sidebar and a sheet. It can be dragged from any empty part, has no button in the taskbar, and draws the keyboard's focus ring.
- `NavItem` goes in the sidebar, with a dot for its state. `GlyphButton`, `Select`, `Text` and `Message`, which keeps its space so nothing moves, go in the sheet.
- `Entries` lists things as tiles when they have pictures, and as numbered rows when they don't.

More are added when an app needs them.

## Update to a new SELF version

```bash
python tools/update.py path/to/designs/systems/self
```

This writes `src/self_qt/tokens.py`, `src/self_qt/wordmark.json` and `DESIGN_SYSTEM_VERSION` from SELF's files, with the colors of its default theme, Plum and sky. Changes to components are in SELF's changelog and have to be applied to the widgets by hand.

## Differences from SELF

- `WidgetWindow` and the tiles of `Entries` aren't SELF components. The window is laid out like undertone, in [hazylua/widgets](https://github.com/hazylua/widgets).
- The wordmark isn't a link, so its underscore shows only under the pointer.
- Hovered colors change at once.
- Words are drawn as shapes, like egui draws them, because Windows gives Qt's own text colored edges. Tooltips still have them.

## License

Anyone may use, change and share this for free for noncommercial purposes. Selling it or using it commercially is not allowed. The terms are [PolyForm Noncommercial 1.0.0](LICENSE).

Companies can ask for a commercial license at [hazylua@proton.me](mailto:hazylua@proton.me).

The font, [IBM Plex Sans 3.006](src/self_qt/fonts/ibm-plex-sans/OFL.txt), has its own license, the SIL Open Font License 1.1. So do the wordmark's letters, which are outlines of [Familjen Grotesk](wordmark-LICENSE.txt).
