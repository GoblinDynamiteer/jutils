"""Give the running application the look of a theme, or the system's look back."""

import tempfile
from collections.abc import Callable
from dataclasses import asdict
from importlib.resources import files
from pathlib import Path
from string import Template
from typing import override

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QLabel, QProxyStyle, QTreeView, QWidget

from .model import DEFAULT_CORNERS, Corners, Theme, ThemeColors

_STYLE = "Fusion"
_RESOURCES = files(__package__)


class _IconFiles:
    """The icons in a theme's colors. A stylesheet needs files and can't recolor them.

    The files are removed together with this object, or when the app closes.
    """

    def __init__(self) -> None:
        self._folder = tempfile.TemporaryDirectory(prefix="jutils-", ignore_cleanup_errors=True)

    def path(self, name: str, color: str) -> str:
        path = Path(self._folder.name) / f"{name}-{color[1:]}.svg"
        if not path.exists():
            svg = _RESOURCES.joinpath("icons", f"{name}.svg").read_text(encoding="utf-8")
            path.write_text(svg.replace("currentColor", color), encoding="utf-8")
        return path.as_posix()


class _Style(QProxyStyle):
    """Fusion, with the right row heights in trees that are filled before they are shown.

    Qt measures the rows when such a tree is put in a layout, before the stylesheet's padding
    counts, and doesn't measure them again.
    """

    def __init__(self) -> None:
        super().__init__(_STYLE)

    @override
    def polish(self, target: QWidget | QApplication | QPalette) -> None:
        super().polish(target)
        if isinstance(target, QTreeView):
            target.scheduleDelayedItemsLayout()


class AppStyler:
    """Gives the application the look of a theme, and the system's look back.

    Use one per application, and keep it for as long as the application runs. A theme replaces
    a palette or stylesheet that the application has set on ``QApplication`` itself.
    """

    def __init__(self, app: QApplication) -> None:
        """Prepare for theming. The look doesn't change yet.

        Args:
            app: The running application.
        """
        self._app = app
        self._system_style: str | None = None  # set while a theme is in use
        self._icons = _IconFiles()
        app.fontChanged.connect(self._refresh_fonts)

    def apply(self, theme: Theme | None, corners: Corners = DEFAULT_CORNERS) -> None:
        """Change the look of the whole application.

        Args:
            theme: The theme to show, or ``None`` for the system's look.
            corners: How round the corners are. Not used for the system's look.
        """
        if theme is not None:
            self._show(theme, corners)
        elif self._system_style is not None:
            self._app.setStyleSheet("")
            self._app.setStyle(self._system_style)
            self._app.setPalette(QPalette())  # an empty palette follows the system
            self._system_style = None
            self._refresh_links()

    def system_theme(self) -> Theme:
        """Describe the system's look as a theme, to draw a sketch of it.

        Returns:
            A theme named "System", without an id.
        """
        themed = self._system_style is not None
        palette = self._app.style().standardPalette() if themed else self._app.palette()

        def color(role: QPalette.ColorRole) -> str:
            return palette.color(QPalette.ColorGroup.Active, role).name()

        role = QPalette.ColorRole
        return Theme(
            "System",
            color(role.Window),
            color(role.Base),
            color(role.WindowText),
            color(role.Highlight),
        )

    def _show(self, theme: Theme, corners: Corners) -> None:
        first = self._system_style is None
        if first:
            # Qt can't go back to its default style, so its name is needed later.
            self._system_style = self._app.style().name()
            self._app.setStyle(_Style())
        self._app.setPalette(build_palette(theme.colors))
        self._app.setStyleSheet(build_style_sheet(theme.colors, corners, self._icons.path))
        if first:
            self._refresh_fonts()  # the app font may have changed just before
        self._refresh_links()

    def _refresh_fonts(self) -> None:
        """With a stylesheet, only windows follow a new app font until the sheet is set again."""
        if self._system_style is not None:
            self._app.setStyleSheet(self._app.styleSheet())

    def _refresh_links(self) -> None:
        """Labels keep the link color they were created with until their text is set again."""
        for label in self._app.allWidgets():
            if isinstance(label, QLabel) and "<a " in (text := label.text()):
                label.clear()
                label.setText(text)


def build_palette(colors: ThemeColors) -> QPalette:
    """Build the Qt palette of a theme.

    Args:
        colors: The colors of the theme.

    Returns:
        A palette with every role set, also for disabled widgets.
    """
    role = QPalette.ColorRole
    normal = {
        role.Window: colors.background,
        role.WindowText: colors.text,
        role.Base: colors.surface,
        role.AlternateBase: colors.header,
        role.Text: colors.text,
        role.PlaceholderText: colors.placeholder,
        role.Button: colors.button,
        role.ButtonText: colors.text,
        role.BrightText: colors.text,
        role.ToolTipBase: colors.surface,
        role.ToolTipText: colors.text,
        role.Highlight: colors.selection,
        role.HighlightedText: colors.text,
        role.Accent: colors.accent,
        role.Link: colors.accent_text,
        role.LinkVisited: colors.accent_text,
        role.Light: colors.border_strong,
        role.Midlight: colors.button_hover,
        role.Mid: colors.border,
        role.Dark: colors.border_strong,
        role.Shadow: colors.border,
    }
    disabled = {
        role.WindowText: colors.disabled,
        role.Text: colors.disabled,
        role.ButtonText: colors.disabled,
        role.PlaceholderText: colors.disabled,
        role.HighlightedText: colors.disabled,
        role.Highlight: colors.hover,
        role.Link: colors.disabled,
        role.LinkVisited: colors.disabled,
        role.Accent: colors.disabled,
    }
    palette = QPalette()
    for key, value in normal.items():
        palette.setColor(key, QColor(value))
    for key, value in disabled.items():
        palette.setColor(QPalette.ColorGroup.Disabled, key, QColor(value))
    return palette


def build_style_sheet(
    colors: ThemeColors, corners: Corners, icon_path: Callable[[str, str], str]
) -> str:
    """Build the Qt stylesheet of a theme. It never sets a font or a text size.

    Args:
        colors: The colors of the theme.
        corners: How round the corners are.
        icon_path: Called with an icon's name and a color. Returns the path of an icon file in
            that color.

    Returns:
        The stylesheet for the whole application.
    """
    radii = {f"r{full}": f"{corners.radius(full)}px" for full in range(1, 11)}
    values = (
        asdict(colors)
        | radii
        | {
            "image_down": icon_path("down", colors.muted),
            "image_down_disabled": icon_path("down", colors.disabled),
            "image_up": icon_path("up", colors.muted),
            "image_up_disabled": icon_path("up", colors.disabled),
            "image_check": icon_path("check", colors.on_accent),
            "image_check_disabled": icon_path("check", colors.surface),
            "image_check_menu": icon_path("check", colors.accent_text),
            "image_dash": icon_path("dash", colors.on_accent),
            "image_dash_disabled": icon_path("dash", colors.surface),
        }
    )
    template = _RESOURCES.joinpath("style.qss").read_text(encoding="utf-8")
    return Template(template).substitute(values)
