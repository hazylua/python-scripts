from dataclasses import dataclass

_SEPARATOR = "--------"
_UNUSABLE_NOTE = "You cannot use this item. Its stats will be ignored"


@dataclass(frozen=True)
class Item:
    item_class: str
    rarity: str
    names: tuple[str, ...]
    sections: tuple[tuple[str, ...], ...]

    @property
    def title(self) -> str:
        return ", ".join(self.names)


def parse_item(text: str) -> Item | None:
    sections = _split_sections(text)
    if len(sections) < 2 or len(sections[0]) < 3:
        return None
    class_line, rarity_line, *names = sections[0]
    item_class, rarity = _value_after_label(class_line), _value_after_label(rarity_line)
    if not item_class or not rarity:
        return None
    details = sections[1:]
    if names == [_UNUSABLE_NOTE]:
        names, details = details[0], [names, *details[1:]]
    return Item(item_class, rarity, tuple(names), tuple(map(tuple, details)))


def group_by_class(items: tuple[Item, ...]) -> dict[str, list[tuple[int, Item]]]:
    groups: dict[str, list[tuple[int, Item]]] = {}
    for number, item in enumerate(items, start=1):
        groups.setdefault(item.item_class, []).append((number, item))
    return groups


def _split_sections(text: str) -> list[list[str]]:
    sections: list[list[str]] = [[]]
    for line in map(str.strip, text.splitlines()):
        if line == _SEPARATOR:
            sections.append([])
        elif line:
            sections[-1].append(line)
    return [section for section in sections if section]


def _value_after_label(line: str) -> str:
    return line.partition(": ")[2].strip()
