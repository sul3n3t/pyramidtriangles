"""
Gentle changes from one color to another.
"""

from ..color import RGB, Color


def ease(amount: float) -> float:
    """Limits an amount to [0, 1], and makes it start and stop gently."""
    amount = min(max(amount, 0.0), 1.0)
    return amount * amount * (3 - 2 * amount)


def blend(start: Color, end: Color, amount: float) -> Color:
    """Mixes two colors. An amount of 0 is all `start`, and 1 is all `end`."""
    amount = min(max(amount, 0.0), 1.0)
    if amount == 0:
        return start
    if amount == 1:
        return end
    return RGB(*(a + (b - a) * amount for a, b in zip(start.rgb, end.rgb, strict=True)))
