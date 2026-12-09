"""Small text-formatting helpers shared by the evidence and signal sentences."""
from __future__ import annotations


def format_amount(value: float) -> str:
    """Format an amount in EUR for a sentence: 1850 -> '1850', 2300.5 -> '2300.5', 1e6 -> '1000000'.

    Never uses scientific notation (unlike the `:g` format) so a large amount stays readable.
    """
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")
