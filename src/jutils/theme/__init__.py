"""A theme picker for PySide6 apps.

>>> self.themes = ThemeController(settings, self)
>>> self.themes.add_to_menu(view_menu)
>>> self.themes.restore()
"""

from .builtin import BUILTIN_THEMES
from .controller import ThemeController
from .model import Corners, Theme, ThemeColors
from .store import ThemeStore, ThemeStoreError

__all__ = [
    "BUILTIN_THEMES",
    "Corners",
    "Theme",
    "ThemeColors",
    "ThemeController",
    "ThemeStore",
    "ThemeStoreError",
]
