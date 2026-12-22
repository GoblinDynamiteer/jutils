"""Common widgets in one window, to see what a theme does to them.

Run it with: uv run examples/theme_demo.py
"""

import sys

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from jutils.theme import ThemeController


class DemoWindow(QMainWindow):
    def __init__(self, settings: QSettings, store=None) -> None:
        super().__init__()
        self.setWindowTitle("Theme demo")
        self.resize(980, 660)

        file_menu = self.menuBar().addMenu("&File")
        file_menu.addAction("&Quit", self.close)
        view_menu = self.menuBar().addMenu("&View")
        wrap = view_menu.addAction("&Wrap lines")
        wrap.setCheckable(True)
        wrap.setChecked(True)
        view_menu.addAction("Not available").setEnabled(False)
        view_menu.addSeparator()
        self.themes = ThemeController(settings, self, store)
        self.themes.add_to_menu(view_menu)

        toolbar = self.addToolBar("Main")
        toolbar.addAction("Open")
        pinned = toolbar.addAction("Pinned")
        pinned.setCheckable(True)
        pinned.setChecked(True)
        toolbar.addAction("Disabled").setEnabled(False)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._controls(), "Controls")
        self.tabs.addTab(self._views(), "Lists")
        self.tabs.addTab(QPlainTextEdit("Some text.\n\n" * 60), "Text")
        self.tabs.addTab(QWidget(), "Disabled")
        self.tabs.setTabEnabled(3, False)
        central = QWidget()
        QVBoxLayout(central).addWidget(self.tabs)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")

        self.themes.restore()

    def _controls(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        for title, enabled in (("Enabled", True), ("Disabled", False)):
            group = QGroupBox(title)
            form = QFormLayout(group)
            form.addRow("Text", QLineEdit("Written text"))
            empty = QLineEdit()
            empty.setPlaceholderText("Placeholder")
            form.addRow("Empty", empty)
            combo = QComboBox()
            combo.addItems(["First", "Second", "Third"])
            form.addRow("Choice", combo)
            form.addRow("Number", QSpinBox())
            date = QDateEdit()
            date.setCalendarPopup(True)
            form.addRow("Date", date)
            checked, partly = QCheckBox("Checked"), QCheckBox("Partly checked")
            checked.setChecked(True)
            partly.setCheckState(Qt.CheckState.PartiallyChecked)
            for box in (checked, partly, QCheckBox("Not checked")):
                form.addRow(box)
            on = QRadioButton("On")
            on.setChecked(True)
            form.addRow(on)
            form.addRow(QRadioButton("Off"))
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setValue(40)
            form.addRow("Slider", slider)
            progress = QProgressBar()
            progress.setValue(60)
            form.addRow("Progress", progress)
            form.addRow(QLabel('Text with <a href="https://example.com">a link</a>'))
            toggle = QPushButton("Toggle")
            toggle.setCheckable(True)
            toggle.setChecked(True)
            row = QHBoxLayout()
            row.addWidget(QPushButton("Button"))
            row.addWidget(toggle)
            form.addRow(row)
            group.setEnabled(enabled)
            layout.addWidget(group)
        return page

    def _views(self) -> QWidget:
        splitter = QSplitter()
        names = QListWidget()
        names.addItems([f"Row {number}" for number in range(1, 41)])
        names.setCurrentRow(1)
        tree = QTreeWidget()
        tree.setHeaderLabels(["Name", "Size"])
        for name in ("Pictures", "Music"):
            parent = QTreeWidgetItem(tree, [name, ""])
            for number in range(1, 4):
                QTreeWidgetItem(parent, [f"File {number}", f"{number * 12} kB"])
        tree.expandAll()
        table = QTableWidget(12, 3)
        table.setAlternatingRowColors(True)
        table.setHorizontalHeaderLabels(["One", "Two", "Three"])
        for row in range(12):
            for column in range(3):
                table.setItem(row, column, QTableWidgetItem(str(row * 3 + column)))
        table.setCurrentCell(2, 1)
        for view in (names, tree, table):
            splitter.addWidget(view)
        splitter.setSizes([180, 300, 420])
        return splitter


def main() -> int:
    app = QApplication(sys.argv)
    window = DemoWindow(QSettings("jutils", "theme-demo"))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
