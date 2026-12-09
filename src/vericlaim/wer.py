"""Word error rate: the share of words a transcript gets wrong against its label (D42)."""
from __future__ import annotations

import re
import unicodedata


def words(text: str) -> list[str]:
    """Lower-case words without accents or punctuation; `1,850` and `2026-11-17` stay one word."""
    plain = "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))
    plain = re.sub(r"(?<=\d)[,.](?=\d)", "", plain)  # 1,850 == 1850
    return re.findall(r"[a-z0-9]+(?:-[0-9]+)*", plain)


def word_error_rate(reference: str, hypothesis: str) -> float:
    """(substitutions + deletions + insertions) / number of reference words, by edit distance on words."""
    ref, hyp = words(reference), words(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    previous = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, start=1):
        current = [i]
        for j, h in enumerate(hyp, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (r != h)))
        previous = current
    return previous[-1] / len(ref)
