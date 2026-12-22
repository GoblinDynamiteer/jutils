"""Color arithmetic on ``#rrggbb`` strings."""

import re
from collections.abc import Iterable

_HEX = re.compile(r"#[0-9a-f]{6}")
_STEPS = 50


def normalize(color: str) -> str:
    """Convert a color to lower-case ``#rrggbb``.

    Args:
        color: Six hex digits, with or without a leading ``#``. Upper case and surrounding
            spaces are fine.

    Returns:
        The color as lower-case ``#rrggbb``.

    Raises:
        TypeError: If ``color`` is not a string.
        ValueError: If ``color`` is not six hex digits.
    """
    if not isinstance(color, str):
        raise TypeError(f"'{color}' is not a string")
    text = color.strip().lower()
    if not text.startswith("#"):
        text = f"#{text}"
    if not _HEX.fullmatch(text):
        raise ValueError(f"not a #rrggbb color: {color!r}")
    return text


def _channels(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def mix(first: str, second: str, amount: float) -> str:
    """Blend two colors.

    Args:
        first: The color to start from, as ``#rrggbb``.
        second: The color to blend in, as ``#rrggbb``.
        amount: How much of ``second`` to use, from 0 (none) to 1 (only ``second``).

    Returns:
        The blended color as ``#rrggbb``.
    """
    pairs = zip(_channels(first), _channels(second), strict=True)
    return "#" + "".join(f"{round(a + (b - a) * amount):02x}" for a, b in pairs)


def luminance(color: str) -> float:
    """Calculate the relative luminance of a color, as WCAG 2 defines it.

    Args:
        color: The color as ``#rrggbb``.

    Returns:
        The luminance, from 0 (black) to 1 (white).
    """

    def linear(channel: int) -> float:
        value = channel / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = map(linear, _channels(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """Calculate the WCAG 2 contrast ratio of two colors. Their order doesn't matter.

    Args:
        first: One color, as ``#rrggbb``.
        second: The other color, as ``#rrggbb``.

    Returns:
        The ratio, from 1 (same luminance) to 21 (black on white).
    """
    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


def worst_contrast(color: str, backgrounds: Iterable[str]) -> float:
    """Find the lowest contrast of a color on several backgrounds.

    Args:
        color: The text color, as ``#rrggbb``.
        backgrounds: The colors it can stand on, as ``#rrggbb``. At least one.

    Returns:
        The lowest contrast ratio.
    """
    return min(contrast(color, background) for background in backgrounds)


def readable_extreme(backgrounds: Iterable[str]) -> str:
    """Choose black or white, whichever is easier to read on all the backgrounds.

    Args:
        backgrounds: The colors the text can stand on, as ``#rrggbb``. At least one.

    Returns:
        ``#000000`` or ``#ffffff``.
    """
    backgrounds = tuple(backgrounds)
    return max(("#ffffff", "#000000"), key=lambda color: worst_contrast(color, backgrounds))


def ensure_contrast(color: str, backgrounds: Iterable[str], minimum: float) -> str:
    """Move a color towards black or white until it is readable on every background.

    The color changes as little as possible.

    Args:
        color: The color to start from, as ``#rrggbb``.
        backgrounds: The colors it can stand on, as ``#rrggbb``. At least one.
        minimum: The contrast ratio to reach on each background.

    Returns:
        The adjusted color as ``#rrggbb``. If the backgrounds make the minimum impossible, it
        is plain black or white.
    """
    backgrounds = tuple(backgrounds)
    target = readable_extreme(backgrounds)
    for step in range(_STEPS + 1):
        candidate = mix(color, target, step / _STEPS)
        if worst_contrast(candidate, backgrounds) >= minimum:
            return candidate
    return target
