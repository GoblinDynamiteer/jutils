"""The window with a card for every theme."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QPersistentModelIndex,
    QPointF,
    QRectF,
    QSize,
    Qt,
)
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListView,
    QMessageBox,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from .editor import ThemeEditor
from .model import Corners, Theme
from .preview import SKETCH_SIZE, paint_check, paint_sketch
from .store import ThemeStoreError

if TYPE_CHECKING:
    from .controller import ThemeController

_THEME_ROLE = Qt.ItemDataRole.UserRole
_IN_USE_ROLE = Qt.ItemDataRole.UserRole + 1
_MARGIN = 10

type _Index = QModelIndex | QPersistentModelIndex


class _ThemeModel(QAbstractListModel):
    """Row 0 is the system's look, with an empty id. The themes follow."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._themes: list[Theme] = []
        self._in_use = ""

    def reset(self, themes: list[Theme], in_use: str) -> None:
        self.beginResetModel()
        self._themes = themes
        self._in_use = in_use
        self.endResetModel()

    def set_in_use(self, theme_id: str) -> None:
        self._in_use = theme_id
        if self._themes:
            self.dataChanged.emit(self.index(0), self.index(len(self._themes) - 1))

    def row_of(self, theme_id: str) -> int:
        return next((i for i, theme in enumerate(self._themes) if theme.id == theme_id), 0)

    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._themes)

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        theme = self._themes[index.row()]
        in_use = theme.id == self._in_use
        if role == Qt.ItemDataRole.DisplayRole:
            return theme.name
        if role == Qt.ItemDataRole.AccessibleTextRole:
            return f"{theme.name}, in use" if in_use else theme.name
        if role == _THEME_ROLE:
            return theme
        if role == _IN_USE_ROLE:
            return in_use
        return None


class _CardDelegate(QStyledItemDelegate):
    def __init__(self, controller: ThemeController, parent: QWidget) -> None:
        super().__init__(parent)
        self._controller = controller

    def sizeHint(self, option: QStyleOptionViewItem, index: _Index) -> QSize:
        return QSize(
            SKETCH_SIZE.width() + 2 * _MARGIN,
            SKETCH_SIZE.height() + 2 * _MARGIN + option.fontMetrics.height() + 8,
        )

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: _Index) -> None:
        theme: Theme = index.data(_THEME_ROLE)
        palette = option.palette
        corners = self._controller.corners
        card = QRectF(option.rect).adjusted(2, 2, -2, -2)
        sketch = QRectF(
            card.center().x() - SKETCH_SIZE.width() / 2,
            option.rect.top() + _MARGIN,
            SKETCH_SIZE.width(),
            SKETCH_SIZE.height(),
        )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if selected or option.state & QStyle.StateFlag.State_MouseOver:
            fill = QColor(palette.highlight().color())
            fill.setAlphaF(1.0 if selected else 0.4)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(card, corners.radius(10), corners.radius(10))

        paint_sketch(painter, sketch, theme.colors, corners)
        in_use = index.data(_IN_USE_ROLE)
        outline = theme.colors.accent if in_use else theme.colors.border_strong
        painter.setPen(QPen(QColor(outline), 2 if in_use else 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(sketch, corners.radius(8), corners.radius(8))
        if in_use:
            paint_check(painter, sketch.topRight() + QPointF(-14, 14), theme.colors)

        painter.setPen((palette.highlightedText() if selected else palette.text()).color())
        painter.setFont(option.font)
        label = QRectF(
            sketch.left(), sketch.bottom(), sketch.width(), card.bottom() - sketch.bottom()
        )
        name = option.fontMetrics.elidedText(
            theme.name, Qt.TextElideMode.ElideRight, int(label.width())
        )
        painter.drawText(label, Qt.AlignmentFlag.AlignCenter, name)
        painter.restore()


class ThemePicker(QDialog):
    """Shows the themes. A click, or Enter on a card, changes the whole app at once."""

    def __init__(self, controller: ThemeController, parent: QWidget | None = None) -> None:
        """Create the window and select the theme in use.

        Args:
            controller: Where the themes come from, and what a choice is sent to.
            parent: The parent widget.
        """
        super().__init__(parent)
        self.setWindowTitle("Theme")
        self._controller = controller

        self.model = _ThemeModel(self)
        self.view = QListView()
        self.view.setAccessibleName("Themes")
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setUniformItemSizes(True)
        self.view.setSpacing(4)
        self.view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.view.setMouseTracking(True)
        self.view.setItemDelegate(_CardDelegate(controller, self.view))
        self.view.setModel(self.model)

        self.new_button = QPushButton("&New…")
        self.edit_button = QPushButton("&Edit…")
        self.delete_button = QPushButton("&Delete…")
        self.close_button = QPushButton("Close")
        self.corners_box = QComboBox()
        for corners in Corners:
            self.corners_box.addItem(corners.name.capitalize(), corners)
        self.corners_box.setCurrentIndex(list(Corners).index(controller.corners))
        corners_label = QLabel("C&orners")
        corners_label.setBuddy(self.corners_box)

        buttons = QHBoxLayout()
        for button in (self.new_button, self.edit_button, self.delete_button):
            buttons.addWidget(button)
        buttons.addStretch(1)
        buttons.addWidget(corners_label)
        buttons.addWidget(self.corners_box)
        buttons.addSpacing(12)
        buttons.addWidget(self.close_button)
        # Enter belongs to the cards, so no button may take it.
        for button in (self.new_button, self.edit_button, self.delete_button, self.close_button):
            button.setAutoDefault(False)

        layout = QVBoxLayout(self)
        layout.addWidget(self.view, 1)
        layout.addLayout(buttons)
        self.resize(910, 640)

        self.view.clicked.connect(self._use)
        self.view.activated.connect(self._use)
        self.view.selectionModel().currentChanged.connect(self._update_buttons)
        self.new_button.clicked.connect(self._new)
        self.edit_button.clicked.connect(self._edit)
        self.delete_button.clicked.connect(self._delete)
        self.close_button.clicked.connect(self.close)
        self.corners_box.activated.connect(self._use_corners)
        controller.theme_changed.connect(self._theme_changed)

        self.reload()
        self.view.setFocus()

    def reload(self, select: str | None = None) -> None:
        """Read the themes again.

        Args:
            select: The id of the theme to select, or ``None`` for the theme in use.
        """
        in_use = self._controller.current_id
        themes = [self._controller.system_theme(), *self._controller.themes()]
        self.model.reset(themes, in_use)
        index = self.model.index(self.model.row_of(in_use if select is None else select))
        self.view.setCurrentIndex(index)
        self.view.scrollTo(index)
        self._update_buttons()
        self._update_corners()

    def _current(self) -> Theme:
        return self.view.currentIndex().data(_THEME_ROLE) or self.model.index(0).data(_THEME_ROLE)

    def _use(self, index: QModelIndex) -> None:
        theme: Theme = index.data(_THEME_ROLE)
        if theme.id != self._controller.current_id:
            self._controller.choose(theme if theme.id else None)

    def _use_corners(self, row: int) -> None:
        self._controller.choose_corners(list(Corners)[row])

    def _theme_changed(self) -> None:
        self.model.set_in_use(self._controller.current_id)
        self._update_corners()

    def _update_corners(self) -> None:
        themed = self._controller.current is not None
        self.corners_box.setEnabled(themed)
        self.corners_box.setToolTip("" if themed else "Pick a theme first")

    def _update_buttons(self) -> None:
        custom = self._current().is_custom
        for button in (self.edit_button, self.delete_button):
            button.setEnabled(custom)
            button.setToolTip("" if custom else "Only for your own themes")

    def _names(self) -> set[str]:
        return {self.model.index(row).data() for row in range(self.model.rowCount())}

    def _new(self) -> None:
        base, names = self._current(), self._names()
        name, number = "My theme", 2
        while name in names:
            name, number = f"My theme {number}", number + 1
        start = Theme(name, base.background, base.surface, base.text, base.accent)
        self._run_editor(ThemeEditor(start, names, self))

    def _edit(self) -> None:
        theme = self._current()
        self._run_editor(ThemeEditor(theme, self._names() - {theme.name}, self))

    def _run_editor(self, editor: ThemeEditor) -> None:
        if editor.exec():
            try:
                saved = self._controller.store.save(editor.theme())
            except ThemeStoreError as error:
                QMessageBox.warning(self, "Theme not saved", str(error))
            else:
                self._controller.choose(saved)
                self.reload(saved.id)
        editor.deleteLater()

    def _delete(self) -> None:
        theme = self._current()
        answer = QMessageBox.question(
            self,
            "Delete theme",
            f"Delete “{theme.name}”? It disappears from all your apps.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._controller.store.delete(theme.id)
        except ThemeStoreError as error:
            QMessageBox.warning(self, "Theme not deleted", str(error))
            return
        if theme.id == self._controller.current_id:
            self._controller.choose(None)
        self.reload()
