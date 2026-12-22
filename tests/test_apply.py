import re

import pytest
from PySide6.QtGui import QFont, QImage
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from jutils.theme import BUILTIN_THEMES, Corners
from jutils.theme.apply import build_style_sheet

NORD = next(theme for theme in BUILTIN_THEMES if theme.id == "nord")
LATTE = next(theme for theme in BUILTIN_THEMES if theme.id == "catppuccin-latte")


def look(app):
    return app.style().name(), app.palette().window().color().name(), app.styleSheet()


def test_palette_and_back(app, styler):
    app.setStyle("Windows")
    before = look(app)
    styler.apply(NORD)
    assert app.palette().window().color().name() == NORD.background
    styler.apply(LATTE)
    styler.apply(None)
    assert look(app) == before
    styler.apply(None)
    assert look(app) == before


def test_system_sketch_is_the_same_with_and_without_a_theme(styler):
    before = styler.system_theme()
    styler.apply(NORD)
    assert styler.system_theme() == before


@pytest.mark.parametrize("theme", BUILTIN_THEMES, ids=lambda theme: theme.id)
def test_style_sheet(app, styler, theme):
    styler.apply(theme)
    sheet = app.styleSheet()
    assert not re.search(r"[{;\s]font[-\w]*\s*:", sheet)
    images = set(re.findall(r'url\("([^"]+)"\)', sheet))
    assert images
    assert not any(QImage(path).isNull() for path in images)


def test_text_size_still_follows_the_app(app, styler):
    before = QFont(app.font())
    window = QWidget()
    layout = QVBoxLayout(window)
    button, own = QPushButton("Text"), QLabel("Own size")
    font = QFont(before)
    font.setPointSize(30)
    own.setFont(font)
    layout.addWidget(button)
    layout.addWidget(own)
    window.show()
    styler.apply(NORD)
    try:
        for size in (before.pointSize() + 5, before.pointSize() + 2):
            font = QFont(before)
            font.setPointSize(size)
            app.setFont(font)
            app.processEvents()
            assert window.font().pointSize() == size
            assert button.font().pointSize() == size
            assert own.font().pointSize() == 30
        styler.apply(LATTE)
        assert button.font().pointSize() == size
        styler.apply(None)
        assert button.font().pointSize() == size
        assert own.font().pointSize() == 30
    finally:
        app.setFont(before)


def test_links_in_existing_labels_change(app, styler):
    label = QLabel('<a href="x">MMMMMMMM</a>')
    label.show()
    styler.apply(NORD)
    app.processEvents()
    image = label.grab().toImage()
    seen = {
        image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())
    }
    assert NORD.colors.accent_text in seen


def test_corners_change_only_the_radii():
    sheets = [build_style_sheet(NORD.colors, corners, lambda *_: "x.svg") for corners in Corners]
    assert len(set(sheets)) == len(sheets)
    assert "border-radius: 10px" in sheets[-1]
    assert len({re.sub(r"radius: [^;]+", "", sheet) for sheet in sheets}) == 1
