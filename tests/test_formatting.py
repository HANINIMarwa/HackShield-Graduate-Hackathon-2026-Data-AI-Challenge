"""Tests for the amount formatter (src/vericlaim/formatting.py)."""
import pytest

from vericlaim.formatting import format_amount


@pytest.mark.parametrize("value, text", [(1850, "1850"), (1850.0, "1850"), (2300.5, "2300.5"),
                                         (1850.25, "1850.25"), (1_000_000, "1000000"), (0, "0"),
                                         (1e9, "1000000000"), (0.1 + 0.2, "0.3")])
def test_format_amount_is_plain_decimal(value, text):
    assert format_amount(value) == text
