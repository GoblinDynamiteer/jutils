"""The user's own themes, in one file that all apps share."""

import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Any

from PySide6.QtCore import QLockFile, QStandardPaths

from .model import CUSTOM_PREFIX, Theme

_FIELDS = ("name", "background", "surface", "text", "accent")
_LOCK_TIMEOUT_MS = 2000


class ThemeStoreError(Exception):
    """The themes could not be saved. The message is fit to show to the user."""


def default_path() -> Path:
    """Find the theme file that all apps share.

    Returns:
        ``jutils/themes.json`` in the user's config folder. The file may not exist.
    """
    config = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericConfigLocation)
    return Path(config) / "jutils" / "themes.json"


class ThemeStore:
    """Reads and writes the theme file.

    Nothing in the file is ever dropped silently: entries that can't be read are written back
    as they were, and a file that isn't valid is copied aside before it is replaced.

    Attributes:
        path: The theme file.
    """

    def __init__(self, path: Path | None = None) -> None:
        """Choose the file. Nothing is read or written yet.

        Args:
            path: The theme file, or ``None`` for the one that all apps share.
        """
        self.path = Path(path) if path is not None else default_path()

    def load(self) -> list[Theme]:
        """Read the user's themes.

        Returns:
            The valid themes, in the order of the file. Empty if the file is missing or broken.
        """
        try:
            document = _parse(self.path.read_bytes())
        except OSError:
            return []
        if document is None:
            return []
        themes: dict[str, Theme] = {}
        for entry in document["themes"]:
            theme = _to_theme(entry)
            if theme is not None:
                themes.setdefault(theme.id, theme)
        return list(themes.values())

    def save(self, theme: Theme) -> Theme:
        """Add a theme, or replace the one with the same id.

        Args:
            theme: The theme to save. It gets a new id if it isn't one of the user's own yet.

        Returns:
            The theme as it was saved, with its id.

        Raises:
            ThemeStoreError: If the file can't be written, or another app keeps it locked.
        """
        if not theme.is_custom:
            theme = Theme(
                theme.name,
                theme.background,
                theme.surface,
                theme.text,
                theme.accent,
                id=f"{CUSTOM_PREFIX}{uuid.uuid4().hex}",
            )
        values = {"id": theme.id} | {key: getattr(theme, key) for key in _FIELDS}

        def change(entries: list[Any]) -> list[Any]:
            for index, entry in enumerate(entries):
                if _entry_id(entry) == theme.id:
                    return [*entries[:index], entry | values, *entries[index + 1 :]]
            return [*entries, values]

        self._update(change)
        return theme

    def delete(self, theme_id: str) -> None:
        """Remove a theme. An id that isn't in the file is ignored.

        Args:
            theme_id: The id of the theme.

        Raises:
            ThemeStoreError: If the file can't be written, or another app keeps it locked.
        """
        self._update(lambda entries: [e for e in entries if _entry_id(e) != theme_id])

    def _update(self, change) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise ThemeStoreError(f"Could not create {self.path.parent}: {error}") from error
        lock = QLockFile(f"{self.path}.lock")
        if not lock.tryLock(_LOCK_TIMEOUT_MS):
            raise ThemeStoreError(f"Could not lock {self.path}. Is another app saving a theme?")
        try:
            document = self._read_for_update()
            document["themes"] = change(document["themes"])
            self._write(document)
        except OSError as error:
            raise ThemeStoreError(f"Could not save {self.path}: {error}") from error
        finally:
            lock.unlock()

    def _read_for_update(self) -> dict[str, Any]:
        try:
            data = self.path.read_bytes()
        except FileNotFoundError:
            return {"themes": []}
        document = _parse(data)
        if document is None:
            if data.strip():
                shutil.copy2(self.path, self._backup_path())
            return {"themes": []}
        return document

    def _backup_path(self) -> Path:
        number = 1
        while (path := self.path.with_name(f"{self.path.name}.broken-{number}")).exists():
            number += 1
        return path

    def _write(self, document: dict[str, Any]) -> None:
        target = self.path.resolve()  # keep a symlinked file a symlink
        temporary = target.with_name(f"{target.name}.tmp")
        text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
        try:
            with temporary.open("w", encoding="utf-8") as file:
                file.write(text)
                file.flush()
                os.fsync(file.fileno())
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def _parse(data: bytes) -> dict[str, Any] | None:
    try:
        document = json.loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return None
    if isinstance(document, dict) and isinstance(document.get("themes"), list):
        return document
    return None


def _entry_id(entry: Any) -> str | None:
    """The id of an entry. One written by hand without an id gets its name as id."""
    if not isinstance(entry, dict):
        return None
    entry_id, name = entry.get("id"), entry.get("name")
    if isinstance(entry_id, str) and entry_id.startswith(CUSTOM_PREFIX):
        return entry_id
    if entry_id is None and isinstance(name, str) and name.strip():
        return f"{CUSTOM_PREFIX}{name.strip()}"
    return None


def _to_theme(entry: Any) -> Theme | None:
    entry_id = _entry_id(entry)
    if entry_id is None:
        return None
    values = [entry.get(key) for key in _FIELDS]
    if not all(isinstance(value, str) and value.strip() for value in values):
        return None
    try:
        return Theme(values[0].strip(), *values[1:], id=entry_id)
    except ValueError:
        return None
