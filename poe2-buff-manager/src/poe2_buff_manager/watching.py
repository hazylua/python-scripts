from dataclasses import dataclass, replace

_SETTLE_SECONDS = 0.4


@dataclass(frozen=True)
class Presence:
    is_on: bool | None = None
    differs_since: float | None = None


def observe(presence: Presence, is_visible: bool, now: float) -> Presence:
    if is_visible == presence.is_on:
        return replace(presence, differs_since=None)
    if presence.differs_since is None:
        return replace(presence, differs_since=now)
    if now - presence.differs_since < _SETTLE_SECONDS:
        return presence
    return Presence(is_on=is_visible)


def pause(presence: Presence) -> Presence:
    return replace(presence, differs_since=None)
