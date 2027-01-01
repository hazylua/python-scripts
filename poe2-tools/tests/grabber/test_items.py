import pytest
from samples import GLOVES, PORTUGUESE_RING, SCEPTRE, UNUSABLE_BOOTS

from poe2_tools.grabber.items import group_by_class, parse_item


def test_reads_a_rare_item_with_its_modifier_tiers():
    item = parse_item(SCEPTRE)
    assert (item.item_class, item.rarity, item.title) == ("Sceptres", "Rare", "Kraken Blow, Shrine Sceptre")
    assert item.sections[-1][0] == '{ Prefix Modifier "Zaffre" (Tier: 2) — Mana }'
    assert sum(map(len, item.sections)) == 8


def test_reads_an_item_with_only_a_base_name():
    assert parse_item(GLOVES).title == "Opulent Gloves"


def test_finds_the_name_below_the_cannot_use_note():
    item = parse_item(UNUSABLE_BOOTS)
    assert item.title == "Dusk Trail, Wrapped Sandals"
    assert item.sections == (("You cannot use this item. Its stats will be ignored",), ("Item Level: 12",))


def test_reads_an_item_from_the_game_in_portuguese():
    item = parse_item(PORTUGUESE_RING)
    assert (item.item_class, item.rarity) == ("Anéis", "Raro")


@pytest.mark.parametrize(
    "text", ["", "hello", "--------", "a\nb\nc\n--------\nd", "Item Class: Gloves\nRarity: Rare", "wtb: a\nhi: b\nc"]
)
def test_ignores_text_that_is_not_an_item(text):
    assert parse_item(text) is None


def test_groups_by_class_and_keeps_the_copy_order_as_the_number():
    gloves, sceptre = parse_item(GLOVES), parse_item(SCEPTRE)
    groups = group_by_class((gloves, sceptre, gloves))
    assert groups == {"Gloves": [(1, gloves), (3, gloves)], "Sceptres": [(2, sceptre)]}
