"""Tests for the word error rate (src/vericlaim/wer.py)."""
import pytest

from vericlaim.wer import word_error_rate, words


def test_identical_texts_have_no_error():
    assert word_error_rate("On 17 November 2026, left side.", "on 17 november 2026 left side") == 0.0


@pytest.mark.parametrize("ref, hyp, expected", [
    ("a b c d", "a b x d", 0.25),      # one substitution
    ("a b c d", "a b d", 0.25),        # one deletion
    ("a b c d", "a b c x d", 0.25),    # one insertion
    ("a b", "", 1.0), ("", "", 0.0), ("", "x", 1.0),
])
def test_edit_distance(ref, hyp, expected):
    assert word_error_rate(ref, hyp) == expected


def test_numbers_and_accents_are_normalised():
    assert words("Il coûte 1,850 euros, le 2026-11-17.") == ["il", "coute", "1850", "euros", "le", "2026-11-17"]
