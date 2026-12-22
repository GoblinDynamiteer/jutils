import re

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QImage, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QLabel,
    QListView,
    QPushButton,
    QTableView,
    QTreeView,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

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


@pytest.mark.parametrize("shown_before", [True, False])
def test_text_size_and_first_theme_change_together(app, styler, shown_before):
    before = QFont(app.font())
    window = QWidget()
    button = QPushButton("Text")
    QVBoxLayout(window).addWidget(button)
    if shown_before:
        window.show()
        app.processEvents()
    try:
        font = QFont(before)
        font.setPointSize(before.pointSize() + 5)
        app.setFont(font)
        styler.apply(NORD)
        window.show()
        app.processEvents()
        assert button.font().pointSize() == before.pointSize() + 5
    finally:
        app.setFont(before)


def colors_in(widget):
    image = widget.grab().toImage()
    return {
        image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())
    }


@pytest.mark.parametrize("view_type", [QListView, QTreeView, QTableView])
@pytest.mark.parametrize("theme", [NORD, LATTE], ids=lambda theme: theme.id)
@pytest.mark.parametrize("enabled", [True, False])
def test_check_boxes_in_item_views(app, styler, theme, view_type, enabled):
    def seen(state):
        item = QStandardItem()
        item.setCheckable(True)
        item.setEnabled(enabled)
        item.setCheckState(state)
        model = QStandardItemModel()
        model.appendRow(item)
        view = view_type()
        view.setModel(model)
        view.move(300, 300)  # away from the mouse, which would give a hover border
        view.show()
        app.processEvents()
        return colors_in(view.viewport())

    styler.apply(theme)
    colors = theme.colors
    fill = colors.accent if enabled else colors.disabled
    assert fill in seen(Qt.CheckState.Checked)
    assert fill in seen(Qt.CheckState.PartiallyChecked)
    unchecked = seen(Qt.CheckState.Unchecked)
    assert fill not in unchecked
    assert (colors.field if enabled else colors.header) in unchecked


def test_rows_of_a_tree_filled_before_it_is_shown(app, styler):
    styler.apply(NORD)
    tree = QTreeWidget()
    item = QTreeWidgetItem(tree, ["Text"])
    window = QWidget()
    QVBoxLayout(window).addWidget(tree)
    window.show()
    app.processEvents()
    height = tree.visualItemRect(item).height()
    assert height > tree.fontMetrics().height()
    tree.doItemsLayout()
    assert tree.visualItemRect(item).height() == height


def test_links_in_existing_labels_change(app, styler):
    label = QLabel('<a href="x">MMMMMMMM</a>')
    label.show()
    styler.apply(NORD)
    app.processEvents()
    assert NORD.colors.accent_text in colors_in(label)


def test_corners_change_only_the_radii():
    sheets = [build_style_sheet(NORD.colors, corners, lambda *_: "x.svg") for corners in Corners]
    assert len(set(sheets)) == len(sheets)
    assert "border-radius: 10px" in sheets[-1]
    assert len({re.sub(r"radius: [^;]+", "", sheet) for sheet in sheets}) == 1
