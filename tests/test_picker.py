import pytest
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QMainWindow, QMessageBox
from shiboken6 import delete, isValid

from jutils.theme import BUILTIN_THEMES, Corners, Theme, ThemeStoreError
from jutils.theme import picker as picker_module
from jutils.theme.editor import ThemeEditor
from jutils.theme.preview import SKETCH_SIZE, paint_sketch

NORD = next(theme for theme in BUILTIN_THEMES if theme.id == "nord")
MINE = Theme("Mine", "#10201a", "#182c24", "#dfeee6", "#6fd3a0")


@pytest.fixture
def picker(app, controller):
    controller.open_picker()
    app.processEvents()
    return controller._picker


def go_to(picker, theme_id):
    picker.view.setCurrentIndex(picker.model.index(picker.model.row_of(theme_id)))


def accept_editor(monkeypatch, **values):
    def fake_exec(editor):
        for key, value in values.items():
            (editor.name_edit if key == "name" else editor.rows[key].edit).setText(value)
        return editor.save_button.isEnabled()

    monkeypatch.setattr(ThemeEditor, "exec", fake_exec)


def test_nothing_changes_before_a_choice(app, start_app):
    before = app.styleSheet(), app.palette().window().color().name(), app.style().name()
    start_app().restore()
    assert (
        app.styleSheet(),
        app.palette().window().color().name(),
        app.style().name(),
    ) == before


def test_choice_is_restored(controller, start_app):
    controller.choose(NORD)
    again = start_app()
    again.restore()
    assert again.current == NORD
    assert again.colors == NORD.colors
    again.choose(None)
    last = start_app()
    last.restore()
    assert last.current is None


def test_missing_theme_keeps_the_setting(app, controller, settings):
    settings.setValue("theme", "user-gone")
    controller.restore()
    assert controller.current is None
    assert settings.value("theme") == "user-gone"


def test_menu(app, start_app):
    window = QMainWindow()
    menu = window.menuBar().addMenu("View")
    controller = start_app(window)
    action = controller.add_to_menu(menu)
    assert menu.actions() == [action]
    action.trigger()
    first = controller._picker
    assert first.isVisible()
    first.close()
    action.trigger()
    assert controller._picker is first
    assert first.isVisible()


def test_picker_opens_on_top_of_a_modal_dialog(app, start_app):
    window = QMainWindow()
    window.show()
    controller = start_app(window)
    controller.open_picker()
    picker = controller._picker
    dialog = QDialog(window)
    dialog.setModal(True)
    dialog.show()
    controller.open_picker(parent=dialog)
    app.processEvents()
    assert controller._picker is picker
    assert picker.parentWidget() is dialog
    assert picker.isWindow()
    assert picker.isVisible()
    QTest.mouseClick(picker.close_button, Qt.MouseButton.LeftButton)
    assert not picker.isVisible()
    dialog.close()
    controller.open_picker()
    assert picker.parentWidget() is window
    assert picker.isVisible()


def test_picker_opens_again_after_its_parent_is_deleted(app, start_app):
    window = QMainWindow()
    controller = start_app(window)
    dialog = QDialog(window)
    controller.open_picker(parent=dialog)
    first = controller._picker
    delete(dialog)
    assert not isValid(first)
    controller.choose(NORD)
    controller.open_picker()
    assert controller._picker.parentWidget() is window
    assert controller._picker.isVisible()


def test_first_card_is_system_and_in_use(picker):
    assert picker.model.index(0).data() == "System"
    assert picker.view.currentIndex().row() == 0
    assert picker.model.rowCount() == len(BUILTIN_THEMES) + 1
    assert picker.model.index(0).data(Qt.ItemDataRole.AccessibleTextRole) == "System, in use"


def test_click_uses_a_theme(app, picker, controller):
    index = picker.model.index(3)
    center = picker.view.visualRect(index).center()
    QTest.mouseClick(
        picker.view.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(center.x(), center.y())
    )
    assert controller.current_id == BUILTIN_THEMES[2].id
    app.processEvents()
    assert not picker.grab().isNull()


def test_arrows_move_and_enter_uses(picker, controller):
    QTest.keyClick(picker.view, Qt.Key.Key_Right)
    assert controller.current is None
    QTest.keyClick(picker.view, Qt.Key.Key_Return)
    assert controller.current == BUILTIN_THEMES[0]
    assert picker.isVisible()
    QTest.keyClick(picker.view, Qt.Key.Key_Down)
    assert picker.view.currentIndex().row() > 2


def test_columns_follow_the_width(app, picker):
    def columns():
        app.processEvents()
        rects = [picker.view.visualRect(picker.model.index(r)) for r in range(14)]
        return sum(rect.top() == rects[0].top() for rect in rects)

    picker.resize(500, 600)
    narrow = columns()
    picker.resize(1200, 600)
    assert columns() > narrow >= 1


def test_only_own_themes_can_be_changed(picker, store):
    mine = store.save(MINE)
    picker.reload(mine.id)
    assert picker.edit_button.isEnabled()
    assert picker.delete_button.isEnabled()
    go_to(picker, "nord")
    assert not picker.edit_button.isEnabled()
    assert not picker.delete_button.isEnabled()


def test_new_theme_is_saved_used_and_shared(picker, controller, store, monkeypatch):
    go_to(picker, "nord")
    accept_editor(monkeypatch, name="Forest", accent="#6fd3a0")
    picker.new_button.click()
    [saved] = store.load()
    assert (saved.name, saved.background, saved.accent) == ("Forest", NORD.background, "#6fd3a0")
    assert controller.current == saved
    assert picker.view.currentIndex().data() == "Forest"


def test_edit_keeps_the_id(picker, controller, store, monkeypatch):
    mine = store.save(MINE)
    controller.choose(mine)
    picker.reload()
    accept_editor(monkeypatch, name="Renamed", background="#000000")
    picker.edit_button.click()
    [saved] = store.load()
    assert saved.id == mine.id
    assert controller.current.background == "#000000"


@pytest.mark.parametrize("answer", ["Yes", "Cancel"])
def test_delete_the_theme_in_use(picker, controller, store, monkeypatch, answer):
    mine = store.save(MINE)
    controller.choose(mine)
    picker.reload()
    button = QMessageBox.StandardButton[answer]
    monkeypatch.setattr(picker_module.QMessageBox, "question", lambda *_: button)
    picker.delete_button.click()
    deleted = answer == "Yes"
    assert store.load() == ([] if deleted else [mine])
    assert controller.current == (None if deleted else mine)


def test_failed_save_is_shown(picker, controller, store, monkeypatch):
    def fail(theme):
        raise ThemeStoreError("disk full")

    shown = []
    monkeypatch.setattr(store, "save", fail)
    monkeypatch.setattr(picker_module.QMessageBox, "warning", lambda *args: shown.append(args[-1]))
    accept_editor(monkeypatch)
    picker.new_button.click()
    assert shown == ["disk full"]
    assert controller.current is None


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("name", " ", "name"),
        ("name", "NORD", "Another"),
        ("text", "#12", "#rrggbb"),
        ("surface", "#ffffff", "readable"),
    ],
)
def test_editor_refuses(app, field, value, message):
    editor = ThemeEditor(MINE, {"Nord"})
    assert editor.save_button.isEnabled()
    edit = editor.name_edit if field == "name" else editor.rows[field].edit
    edit.setText(value)
    assert not editor.save_button.isEnabled()
    assert message in editor.message.text()


@pytest.mark.parametrize("theme", BUILTIN_THEMES, ids=lambda theme: theme.id)
def test_every_builtin_theme_can_be_a_starting_point(app, theme):
    assert ThemeEditor(Theme("Copy", *four(theme))).save_button.isEnabled()


def four(theme):
    return theme.background, theme.surface, theme.text, theme.accent


def test_corners_are_used_and_remembered(app, picker, controller, start_app):
    assert not picker.corners_box.isEnabled()
    controller.choose(NORD)
    assert picker.corners_box.isEnabled()
    before = app.styleSheet()
    picker.corners_box.setCurrentIndex(0)
    picker.corners_box.activated.emit(0)
    assert controller.corners == Corners.SQUARE
    assert app.styleSheet() != before
    assert start_app().corners == Corners.SQUARE


def test_unknown_corners_in_the_settings(settings, start_app):
    settings.setValue("theme_corners", "wavy")
    assert start_app().corners == Corners.SLIGHT


def test_sketch_file_matches_its_size_and_uses_the_colors(app):
    image = QImage(SKETCH_SIZE, QImage.Format.Format_ARGB32)
    image.fill(0)
    with QPainter(image) as painter:
        rect = QRectF(QPointF(0, 0), SKETCH_SIZE)
        paint_sketch(painter, rect, NORD.colors, Corners.SQUARE)
    right, bottom = SKETCH_SIZE.width() - 1, SKETCH_SIZE.height() - 1
    assert image.pixelColor(right, bottom).name() == NORD.colors.background
    assert image.pixelColor(right, 0).name() == NORD.colors.header
    assert image.pixelColor(40, 57).name() == NORD.colors.selection
