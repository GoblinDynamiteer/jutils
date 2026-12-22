"""The window that makes or changes one of the user's own themes."""

from collections.abc import Collection

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .color import normalize
from .model import Theme
from .preview import ThemePreview

_COLOR_FIELDS = (
    ("background", "&Background"),
    ("surface", "&Surface"),
    ("text", "&Text"),
    ("accent", "&Accent"),
)


class _ColorRow(QWidget):
    """A hex field with a button that shows the color and opens the color window."""

    def __init__(self, color: str, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._title = title
        self.edit = QLineEdit(color)
        self.edit.setMaxLength(7)
        self.edit.setMinimumWidth(self.edit.fontMetrics().horizontalAdvance("#dddddd") + 32)
        self.button = QPushButton()
        self.button.setAutoDefault(False)
        self.button.setFixedWidth(48)
        self.button.setToolTip("Choose a color")
        self.button.setAccessibleName(f"Choose {title.lower()} color")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit, 1)
        layout.addWidget(self.button)
        self.setFocusProxy(self.edit)
        self.edit.textChanged.connect(self._show_color)
        self.button.clicked.connect(self._choose)
        self._show_color()

    def color(self) -> str | None:
        try:
            return normalize(self.edit.text())
        except ValueError:
            return None

    def _show_color(self) -> None:
        color = self.color()
        self.button.setStyleSheet(f"QPushButton {{ background: {color}; }}" if color else "")

    def _choose(self) -> None:
        before = self.edit.text()
        dialog = QColorDialog(QColor(self.color() or "#000000"), self)
        dialog.setWindowTitle(f"{self._title} color")
        dialog.currentColorChanged.connect(lambda color: self.edit.setText(color.name()))
        if not dialog.exec():
            self.edit.setText(before)
        dialog.deleteLater()


class ThemeEditor(QDialog):
    """Edits a name and four colors. ``theme()`` is the result once it is accepted."""

    def __init__(
        self,
        theme: Theme,
        taken_names: Collection[str] = (),
        parent: QWidget | None = None,
    ) -> None:
        """Create the window.

        Args:
            theme: The theme to edit. If it isn't one of the user's own, it is the starting point
                for a new theme.
            taken_names: Names that other themes have. Upper and lower case count as the same.
            parent: The parent widget.
        """
        super().__init__(parent)
        self.setWindowTitle("Edit theme" if theme.is_custom else "New theme")
        self._id = theme.id if theme.is_custom else ""
        self._taken = {name.casefold() for name in taken_names}
        self._last_valid = theme

        self.name_edit = QLineEdit(theme.name)
        self.name_edit.setMaxLength(40)
        self.name_edit.selectAll()
        form = QFormLayout()
        form.addRow("&Name", self.name_edit)
        self.rows: dict[str, _ColorRow] = {}
        for key, label in _COLOR_FIELDS:
            row = _ColorRow(getattr(theme, key), label.replace("&", ""))
            row.edit.textChanged.connect(self._refresh)
            self.rows[key] = row
            form.addRow(label, row)

        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setMinimumHeight(self.fontMetrics().lineSpacing() * 3)
        self.preview = ThemePreview(theme.colors)

        left = QVBoxLayout()
        left.addLayout(form)
        left.addWidget(self.message)
        left.addStretch(1)
        columns = QHBoxLayout()
        columns.setSpacing(20)
        columns.addLayout(left, 1)
        columns.addWidget(self.preview, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.save_button = buttons.button(QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.addLayout(columns, 1)
        layout.addWidget(buttons)

        self.name_edit.textChanged.connect(self._refresh)
        self._refresh()

    def theme(self) -> Theme:
        """Get the result.

        Returns:
            The last valid state of the theme. A new theme has no id.
        """
        return self._last_valid

    def _refresh(self) -> None:
        name = self.name_edit.text().strip()
        colors = {key: row.color() for key, row in self.rows.items()}
        problem = ""
        if None in colors.values():
            problem = "Write each color as #rrggbb."
        else:
            theme = Theme(name, **colors, id=self._id)
            self.preview.set_colors(theme.colors)
            if not name:
                problem = "Give the theme a name."
            elif name.casefold() in self._taken:
                problem = "Another theme has this name."
            elif not theme.colors.is_readable:
                problem = (
                    "Text can't be made readable on these colors. "
                    "Make the background and surface both darker, or both lighter."
                )
            else:
                self._last_valid = theme
        self.message.setText(problem)
        self.save_button.setEnabled(not problem)
