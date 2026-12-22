import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtWidgets import QApplication

from jutils.theme import ThemeController, ThemeStore
from jutils.theme.apply import AppStyler


@pytest.fixture(scope="session")
def _app():
    QStandardPaths.setTestModeEnabled(True)
    return QApplication.instance() or QApplication([])


@pytest.fixture
def app(_app):
    yield _app
    for widget in _app.topLevelWidgets():
        widget.close()
        widget.deleteLater()
    _app.processEvents()


@pytest.fixture
def styler(app):
    styler = AppStyler(app)
    yield styler
    styler.apply(None)


@pytest.fixture
def store(tmp_path):
    return ThemeStore(tmp_path / "config" / "themes.json")


@pytest.fixture
def settings(tmp_path):
    return QSettings(str(tmp_path / "app.ini"), QSettings.Format.IniFormat)


@pytest.fixture
def start_app(app, settings, store):
    """Makes the controller of an app that starts. The one before it has then closed."""
    running = []

    def close():
        if running:
            running.pop()._styler.apply(None)

    def start(parent=None):
        close()
        running.append(ThemeController(settings, parent, store))
        return running[-1]

    yield start
    close()


@pytest.fixture
def controller(start_app):
    return start_app()
