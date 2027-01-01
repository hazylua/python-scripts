from datetime import datetime

from samples import GLOVES, SCEPTRE

from poe2_tools.grabber import session
from poe2_tools.grabber.tool import collect
from poe2_tools.shared.tool import Workbench


def test_finishes_the_list_when_turned_off_while_collecting(tmp_path):
    clipboard = []

    def events():
        yield "key"
        for item in (SCEPTRE, GLOVES):
            clipboard.append(item)
            yield "tick"

    desktop = session.Desktop(
        clipboard_version=lambda: len(clipboard),
        read_clipboard=lambda: clipboard[-1],
        write_clipboard=clipboard.append,
        play=lambda _notes: None,
        now=lambda: datetime(2027, 1, 1, 8, 30),
        show=lambda _line: None,
        show_entries=lambda _entries: None,
    )
    workbench = Workbench("F7", tmp_path, desktop.show, desktop.show, desktop.show_entries, desktop.play, desktop.play)
    collect(desktop, workbench, events())
    assert clipboard[-1].startswith("# Path of Exile 2: 2 items")
