"""A theme, and the full set of colors calculated from it."""

from dataclasses import dataclass, field
from enum import StrEnum
from functools import cached_property

from .color import (
    contrast,
    ensure_contrast,
    luminance,
    mix,
    normalize,
    readable_extreme,
    worst_contrast,
)

CUSTOM_PREFIX = "user-"

TEXT_CONTRAST = 5.5
MUTED_CONTRAST = 4.5
PLACEHOLDER_CONTRAST = 3.0
DISABLED_CONTRAST = 3.0
ACCENT_CONTRAST = 3.0


class Corners(StrEnum):
    """How round the corners are. The value is what gets saved.

    Attributes:
        SQUARE: No rounding.
        SLIGHT: A little rounding. This is the default.
        MEDIUM: Between slight and round.
        ROUND: Full rounding.
    """

    SQUARE = "square"
    SLIGHT = "slight"
    MEDIUM = "medium"
    ROUND = "round"

    def radius(self, full: int) -> int:
        """Scale a corner radius to this setting.

        Args:
            full: The radius in px that ``ROUND`` gives.

        Returns:
            The radius in px for this setting.
        """
        return round(full * _CORNER_SCALE[self])


_CORNER_SCALE = {
    Corners.SQUARE: 0.0,
    Corners.SLIGHT: 0.3,
    Corners.MEDIUM: 0.6,
    Corners.ROUND: 1.0,
}
DEFAULT_CORNERS = Corners.SLIGHT


@dataclass(frozen=True)
class ThemeColors:
    """Every color an app needs, as ``#rrggbb``. Use these for custom painting.

    Attributes:
        background: Windows and dialogs.
        surface: Panels, lists and menus.
        header: Table headers, unselected tabs and disabled inputs.
        field: Inputs.
        button: Buttons.
        button_hover: Buttons under the mouse.
        button_pressed: Buttons while they are pressed.
        border: Normal borders and separators.
        border_strong: Borders that must stand out more, and scroll bars.
        hover: List rows and menu bar items under the mouse.
        selection: Selected rows and selected text.
        checked: Checked buttons and progress bars.
        checked_hover: Checked buttons under the mouse.
        text: Normal text.
        muted: Secondary text.
        placeholder: The hint in an empty input.
        disabled: Disabled text.
        accent: Focus borders, checked boxes and sliders.
        accent_text: Links and other text in the accent color.
        on_accent: Text and icons on an accent fill.
        is_dark: Whether the background is darker than the text.
    """

    background: str
    surface: str
    header: str
    field: str
    button: str
    button_hover: str
    button_pressed: str
    border: str
    border_strong: str
    hover: str
    selection: str
    checked: str
    checked_hover: str
    text: str
    muted: str
    placeholder: str
    disabled: str
    accent: str
    accent_text: str
    on_accent: str
    is_dark: bool

    @property
    def plain_backgrounds(self) -> tuple[str, ...]:
        """The colors that all kinds of text can stand on."""
        return (
            self.background,
            self.surface,
            self.header,
            self.field,
            self.button,
            self.button_hover,
            self.button_pressed,
            self.hover,
        )

    @property
    def tinted_backgrounds(self) -> tuple[str, ...]:
        """The accent-colored fills that only normal text stands on."""
        return (self.selection, self.checked, self.checked_hover)

    @property
    def is_readable(self) -> bool:
        """Whether the four base colors leave room for readable text everywhere."""
        text = worst_contrast(self.text, self.plain_backgrounds + self.tinted_backgrounds)
        muted = worst_contrast(self.muted, self.plain_backgrounds)
        return min(text, muted) >= MUTED_CONTRAST


@dataclass(frozen=True)
class Theme:
    """A name and four colors. All other colors are calculated from these.

    Attributes:
        name: The name that the user sees.
        background: Windows and dialogs.
        surface: Panels, lists and menus.
        text: Normal text.
        accent: Focus, selection and links.
        id: What an app saves as its choice, so a theme can be renamed. Empty for a theme that
            isn't saved yet.

    Raises:
        TypeError: If a color is not a string.
        ValueError: If a color is not six hex digits.
    """

    name: str
    background: str
    surface: str
    text: str
    accent: str
    id: str = field(default="", kw_only=True)

    def __post_init__(self) -> None:
        """Normalize the colors."""
        for key in ("background", "surface", "text", "accent"):
            object.__setattr__(self, key, normalize(getattr(self, key)))

    @property
    def is_custom(self) -> bool:
        """Whether this is one of the user's own themes."""
        return self.id.startswith(CUSTOM_PREFIX)

    @cached_property
    def colors(self) -> ThemeColors:
        """All the colors, calculated from the four."""
        return _derive(self)


def _tint(surface: str, accent: str, text: str, amount: float) -> str:
    """Blend up to ``amount`` of the accent into the surface, but keep ``text`` readable on it."""
    color = mix(surface, accent, amount)
    while amount > 0 and contrast(text, color) < MUTED_CONTRAST:
        amount -= 0.02
        color = mix(surface, accent, max(amount, 0))
    return color


def _derive(theme: Theme) -> ThemeColors:
    background, surface = theme.background, theme.surface
    header = mix(background, surface, 0.45)
    field_ = mix(background, surface, 0.35)
    button = mix(surface, theme.text, 0.05)
    button_hover = mix(surface, theme.text, 0.11)
    button_pressed = mix(background, surface, 0.2)
    hover = mix(surface, theme.accent, 0.08)
    plain = (
        background,
        surface,
        header,
        field_,
        button,
        button_hover,
        button_pressed,
        hover,
    )

    text = ensure_contrast(theme.text, plain, TEXT_CONTRAST)
    accent = ensure_contrast(theme.accent, (background, surface, field_), ACCENT_CONTRAST)
    return ThemeColors(
        background=background,
        surface=surface,
        header=header,
        field=field_,
        button=button,
        button_hover=button_hover,
        button_pressed=button_pressed,
        border=mix(surface, text, 0.17),
        border_strong=mix(surface, text, 0.34),
        hover=hover,
        selection=_tint(surface, accent, text, 0.25),
        checked=_tint(surface, accent, text, 0.4),
        checked_hover=_tint(surface, accent, text, 0.48),
        text=text,
        muted=ensure_contrast(mix(text, background, 0.3), plain, MUTED_CONTRAST),
        placeholder=ensure_contrast(mix(text, field_, 0.6), (field_, header), PLACEHOLDER_CONTRAST),
        disabled=ensure_contrast(mix(text, background, 0.6), plain, DISABLED_CONTRAST),
        accent=accent,
        accent_text=ensure_contrast(accent, plain, MUTED_CONTRAST),
        on_accent=readable_extreme([accent]),
        is_dark=luminance(background) < luminance(text),
    )
