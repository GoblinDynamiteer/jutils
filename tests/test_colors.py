import random

import pytest

from jutils.theme import BUILTIN_THEMES, Theme
from jutils.theme.color import contrast, ensure_contrast, mix, normalize, worst_contrast
from jutils.theme.model import (
    ACCENT_CONTRAST,
    DISABLED_CONTRAST,
    MUTED_CONTRAST,
    PLACEHOLDER_CONTRAST,
    TEXT_CONTRAST,
)

every_theme = pytest.mark.parametrize("theme", BUILTIN_THEMES, ids=lambda theme: theme.id)


def test_contrast_matches_the_known_extremes():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#123456", "#123456") == 1


def test_mix():
    assert mix("#000000", "#ffffff", 0) == "#000000"
    assert mix("#000000", "#ffffff", 1) == "#ffffff"


@pytest.mark.parametrize("text", ["#ABCDEF", "abcdef", " #abcdef "])
def test_normalize_accepts(text):
    assert normalize(text) == "#abcdef"


@pytest.mark.parametrize("text", ["", "#fff", "#gggggg", "red"])
def test_normalize_rejects(text):
    with pytest.raises(ValueError):
        normalize(text)


@pytest.mark.parametrize("value", [None, 5])
def test_normalize_rejects_other_types(value):
    with pytest.raises(TypeError):
        normalize(value)


def test_ensure_contrast_keeps_a_color_that_is_good_enough():
    assert ensure_contrast("#eeeeee", ["#000000"], 4.5) == "#eeeeee"


def test_ensure_contrast_gives_the_best_it_can():
    assert ensure_contrast("#777777", ["#000000", "#ffffff"], 4.5) in ("#000000", "#ffffff")


def test_builtin_ids_and_names_are_unique():
    assert len({theme.id for theme in BUILTIN_THEMES}) == len(BUILTIN_THEMES)
    assert len({theme.name.casefold() for theme in BUILTIN_THEMES}) == len(BUILTIN_THEMES)
    assert not any(theme.is_custom or not theme.id for theme in BUILTIN_THEMES)


@every_theme
def test_all_text_is_readable(theme):
    colors = theme.colors
    plain = colors.plain_backgrounds
    assert worst_contrast(colors.text, plain) >= TEXT_CONTRAST
    assert worst_contrast(colors.text, colors.tinted_backgrounds) >= MUTED_CONTRAST
    assert worst_contrast(colors.muted, plain) >= MUTED_CONTRAST
    assert worst_contrast(colors.accent_text, plain) >= MUTED_CONTRAST
    assert worst_contrast(colors.disabled, plain) >= DISABLED_CONTRAST
    assert worst_contrast(colors.placeholder, [colors.field, colors.header]) >= PLACEHOLDER_CONTRAST
    assert contrast(colors.on_accent, colors.accent) >= MUTED_CONTRAST
    assert worst_contrast(colors.accent, [colors.background, colors.surface]) >= ACCENT_CONTRAST
    assert colors.is_readable


@every_theme
def test_disabled_text_is_weaker_than_muted_text(theme):
    colors = theme.colors
    surface = colors.surface
    levels = [contrast(c, surface) for c in (colors.text, colors.muted, colors.disabled)]
    assert levels == sorted(levels, reverse=True)
    assert len(set(levels)) == 3


@every_theme
def test_placeholder_is_clearly_weaker_than_written_text(theme):
    colors = theme.colors
    written = contrast(colors.text, colors.field)
    assert contrast(colors.placeholder, colors.field) <= written * 0.65


def test_is_dark():
    dark = {theme.id for theme in BUILTIN_THEMES if theme.colors.is_dark}
    light = {theme.id for theme in BUILTIN_THEMES} - dark
    assert light == {"catppuccin-latte", "solarized-light", "github-light"}


def test_impossible_colors_are_reported():
    assert not Theme("Bad", "#000000", "#ffffff", "#888888", "#888888").colors.is_readable


def test_any_four_colors_give_a_result():
    rng = random.Random(1)
    for _ in range(300):
        four = [f"#{rng.randrange(1 << 24):06x}" for _ in range(4)]
        assert Theme("Random", *four).colors.text
