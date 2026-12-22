"""What an app uses: remembers the choice, applies it and opens the picker."""

import contextlib

from PySide6.QtCore import QObject, QSettings, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu, QWidget
from shiboken6 import isValid

from .apply import AppStyler
from .builtin import BUILTIN_THEMES
from .model import DEFAULT_CORNERS, Corners, Theme, ThemeColors
from .picker import ThemePicker
from .store import ThemeStore

SETTINGS_KEY = "theme"
CORNERS_KEY = "theme_corners"


class ThemeController(QObject):
    """Themes for one app. The app looks as before until a theme is picked or restored.

    Create one per app, after the ``QApplication``, and keep it while the app runs.

    Attributes:
        theme_changed: Signal with the new ``Theme``, or ``None`` for the system's look. It is
            also sent when the corners change.
        store: The user's own themes.
    """

    theme_changed = Signal(object)

    def __init__(
        self,
        settings: QSettings,
        parent: QObject | None = None,
        store: ThemeStore | None = None,
    ) -> None:
        """Read the corner setting. The look doesn't change until ``restore`` or a choice.

        Args:
            settings: The app's own settings. The choice is saved in the keys ``theme`` and
                ``theme_corners``.
            parent: The owner. If it is a widget, the picker normally opens on top of it.
            store: The user's own themes, or ``None`` for the file that all apps share.
        """
        super().__init__(parent)
        self.store = store or ThemeStore()
        self._settings = settings
        self._styler = AppStyler(QApplication.instance())
        self._current: Theme | None = None
        self._corners = DEFAULT_CORNERS
        self._picker: ThemePicker | None = None
        self._read_corners()

    @property
    def current(self) -> Theme | None:
        """The theme in use, or ``None`` for the system's look."""
        return self._current

    @property
    def current_id(self) -> str:
        """The id of the theme in use. Empty for the system's look."""
        return self._current.id if self._current else ""

    @property
    def colors(self) -> ThemeColors | None:
        """The colors in use, for custom painting. ``None`` for the system's look."""
        return self._current.colors if self._current else None

    @property
    def corners(self) -> Corners:
        """How round the corners are, for custom painting: ``corners.radius(8)``."""
        return self._corners

    def themes(self) -> list[Theme]:
        """List the themes to choose from.

        Returns:
            The built-in themes, then the user's own.
        """
        return [*BUILTIN_THEMES, *self.store.load()]

    def system_theme(self) -> Theme:
        """Describe the system's look as a theme, to draw a sketch of it.

        Returns:
            A theme named "System", without an id.
        """
        return self._styler.system_theme()

    def restore(self) -> None:
        """Apply the saved theme. Call it once at startup.

        If the saved theme is gone, the app keeps the system's look and the setting stays, so the
        theme works again when it comes back.
        """
        saved = self._settings.value(SETTINGS_KEY, "")
        theme = next((theme for theme in self.themes() if theme.id == saved), None)
        if theme is not None:
            self._apply(theme)

    def choose(self, theme: Theme | None) -> None:
        """Apply a theme and remember it.

        Args:
            theme: The theme to use, or ``None`` for the system's look.
        """
        self._apply(theme)
        self._settings.setValue(SETTINGS_KEY, self.current_id)

    def choose_corners(self, corners: Corners) -> None:
        """Change the corners in every theme and remember it.

        Args:
            corners: How round the corners are. The system's look doesn't use it.
        """
        self._corners = corners
        self._settings.setValue(CORNERS_KEY, corners.value)
        if self._current is not None:
            self._apply(self._current)

    def add_to_menu(self, menu: QMenu) -> QAction:
        """Add "Theme…" to a menu. It opens the picker.

        Args:
            menu: The menu to add it to.

        Returns:
            The new action.
        """
        action = QAction("&Theme…", menu)
        action.triggered.connect(self.open_picker)
        menu.addAction(action)
        return action

    # Keyword-only, so that a signal connected to this can't send its own argument as the parent.
    def open_picker(self, *, parent: QWidget | None = None) -> None:
        """Show the window with the themes, or bring it to the front.

        Args:
            parent: The widget to open on top of, or ``None`` for the controller's parent. Give
                the dialog when a modal dialog is open: it blocks a picker that isn't on top of it.
        """
        if parent is None and isinstance(owner := self.parent(), QWidget):
            parent = owner
        # An earlier parent takes the picker with it when it is deleted.
        if self._picker is None or not isValid(self._picker):
            self._picker = ThemePicker(self, parent)
        else:
            if self._picker.parentWidget() is not parent:
                self._picker.setParent(parent, self._picker.windowFlags())  # also hides it
            if not self._picker.isVisible():
                self._picker.reload()
        self._picker.show()
        self._picker.raise_()
        self._picker.activateWindow()

    def _read_corners(self) -> None:
        with contextlib.suppress(ValueError):
            self._corners = Corners(self._settings.value(CORNERS_KEY, DEFAULT_CORNERS.value))

    def _apply(self, theme: Theme | None) -> None:
        self._styler.apply(theme, self._corners)
        self._current = theme
        self.theme_changed.emit(theme)
