from .items import Item, group_by_class
from ..shared.messages import counted, text


def render_list(items: tuple[Item, ...]) -> str:
    blocks = [counted("grabber.list.title", len(items)), text("grabber.list.order")]
    for item_class, numbered in group_by_class(items).items():
        blocks.append(f"## {item_class}")
        for number, item in numbered:
            blocks.append(f"### {number}. {item.title} ({item.rarity})")
            blocks.extend("\n".join(f"- {line}" for line in section) for section in item.sections)
    return "\n\n".join(blocks) + "\n"
