"""Vehicle sides and zones named in free text (French or English), shared by vision and consistency.

`sides_in("portiere avant gauche")` -> {"front", "left"}. Two axes are compared across modalities:
lateral (left / right) and longitudinal (front / rear). `side` means "a lateral impact, side not stated"
and is compatible with left and right. Only whole words are matched, accents are ignored.
"""
from __future__ import annotations

import re
import unicodedata

LATERAL = frozenset({"left", "right"})
LONGITUDINAL = frozenset({"front", "rear"})
_WORDS = {
    "left": ("gauche", "left"),
    "right": ("droite", "droit", "right"),
    "front": ("avant", "front"),
    "rear": ("arriere", "rear"),
    "side": ("lateral", "laterale", "cote", "side"),
}
_PATTERNS = {side: re.compile(r"\b(?:" + "|".join(words) + r")\b") for side, words in _WORDS.items()}


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def sides_in(text: object) -> frozenset[str]:
    """The sides (`left`, `right`, `front`, `rear`, `side`) a text mentions."""
    if not isinstance(text, str):
        return frozenset()
    plain = _plain(text)
    return frozenset(side for side, pattern in _PATTERNS.items() if pattern.search(plain))


def conflicts(a: frozenset[str], b: frozenset[str]) -> list[str]:
    """Axes (`lateral`, `longitudinal`) on which both sets state a side and the two do not overlap."""
    found = []
    for name, axis in (("lateral", LATERAL), ("longitudinal", LONGITUDINAL)):
        left, right = a & axis, b & axis
        if left and right and left.isdisjoint(right):
            found.append(name)
    return found
