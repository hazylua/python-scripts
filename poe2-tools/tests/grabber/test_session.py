from datetime import datetime

import pytest
from samples import GLOVES, SCEPTRE

from poe2_tools.grabber import session, sounds


class FakeDesktop:
    def __init__(self):
        self.version = 0
        self.content = ""
        self.busy = False
        self.played = []
        self.shown = []
        self.entries = ()

    def copy(self, content):
        self.version += 1
        self.content = content

    def read(self):
        if self.busy:
            raise BlockingIOError
        return self.content

    def write(self, content):
        if self.busy:
            raise BlockingIOError
        self.copy(content)

    def as_desktop(self):
        return session.Desktop(
            clipboard_version=lambda: self.version,
            read_clipboard=self.read,
            write_clipboard=self.write,
            play=self.played.append,
            now=lambda: datetime(2027, 1, 1, 8, 30),
            show=self.shown.append,
            show_entries=lambda entries: setattr(self, "entries", entries),
        )


@pytest.fixture
def fake():
    return FakeDesktop()


def copy_all(fake, collecting, *contents):
    for content in contents:
        fake.copy(content)
        session.collect_copied(fake.as_desktop(), collecting)


def test_puts_the_list_on_the_clipboard_and_in_a_file(fake, tmp_path):
    desktop = fake.as_desktop()
    collecting = session.start(desktop, tmp_path, "F7")
    copy_all(fake, collecting, SCEPTRE, GLOVES)
    session.finish(desktop, collecting)
    saved = (tmp_path / "2027-01-01 08-30-00.md").read_text(encoding="utf-8")
    assert fake.content == saved
    assert saved.startswith("# Path of Exile 2: 2 items\n")
    assert "### 1. Kraken Blow, Shrine Sceptre (Rare)" in saved
    assert "- +143(125-149) to maximum Mana" in saved
    assert fake.played == [sounds.STARTED, sounds.COPIED, sounds.COPIED, sounds.STOPPED]


def test_leaves_out_what_was_copied_before_starting(fake, tmp_path):
    fake.copy(SCEPTRE)
    collecting = session.start(fake.as_desktop(), tmp_path, "F7")
    session.collect_copied(fake.as_desktop(), collecting)
    assert collecting.items == []


def test_keeps_an_item_copied_twice_once(fake, tmp_path):
    collecting = session.start(fake.as_desktop(), tmp_path, "F7")
    copy_all(fake, collecting, SCEPTRE, GLOVES, SCEPTRE)
    assert len(collecting.items) == 2


def test_lists_the_items_until_the_next_list_starts(fake, tmp_path):
    collecting = session.start(fake.as_desktop(), tmp_path, "F7")
    copy_all(fake, collecting, SCEPTRE, GLOVES)
    session.finish(fake.as_desktop(), collecting)
    assert [entry.name for entry in fake.entries] == [item.title for item in collecting.items]
    session.start(fake.as_desktop(), tmp_path, "F7")
    assert fake.entries == ()


def test_picks_up_an_item_copied_just_before_stopping(fake, tmp_path):
    collecting = session.start(fake.as_desktop(), tmp_path, "F7")
    fake.copy(GLOVES)
    session.finish(fake.as_desktop(), collecting)
    assert "Opulent Gloves" in fake.content


def test_reads_the_item_once_the_clipboard_is_free_again(fake, tmp_path):
    collecting = session.start(fake.as_desktop(), tmp_path, "F7")
    fake.busy = True
    copy_all(fake, collecting, GLOVES)
    fake.busy = False
    session.collect_copied(fake.as_desktop(), collecting)
    assert len(collecting.items) == 1


def test_leaves_the_clipboard_and_folder_alone_without_items(fake, tmp_path):
    collecting = session.start(fake.as_desktop(), tmp_path, "F7")
    copy_all(fake, collecting, "a chat message")
    session.finish(fake.as_desktop(), collecting)
    assert fake.content == "a chat message"
    assert list(tmp_path.iterdir()) == []
