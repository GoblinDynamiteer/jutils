# jutils

Small helpers for PySide6 apps. The first one is a theme picker.

![The theme picker](docs/picker.png)

- 13 built-in themes, plus "System": the look the app has without a theme.
- Click a card, or use the arrow keys and Enter. The whole app changes at once.
- Make your own themes from four colors. All apps that use `jutils` share them.
- Choose how round the corners are, from square to round.
- Weak and disabled text gets a minimum contrast, so it stays readable in every theme.
- Fonts and text sizes are left alone. `QApplication.setFont()` works as usual, also with a theme.

## Install

The name `jutils` on PyPI is another project, so install from GitHub:

```toml
dependencies = [
  "jutils @ git+https://github.com/GoblinDynamiteer/jutils@stable",
]
```

`stable` only moves forward when the tests pass. To get the newest version and its new themes:

```sh
uv lock --upgrade-package jutils
```

It needs Python 3.12 or newer. The only dependency is `PySide6-Essentials`.

## Use

```python
from jutils.theme import ThemeController


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings) -> None:
        super().__init__()
        view_menu = self.menuBar().addMenu("&View")
        self.themes = ThemeController(settings, self)
        self.themes.add_to_menu(view_menu)  # adds "Theme…"
        self.themes.restore()  # uses the saved theme at startup
```

The choice is saved in the app's own `QSettings`, in the key `theme`, and the
corners in `theme_corners`. The app looks as before until a theme is picked.

Don't set a palette or a stylesheet on `QApplication` yourself: a theme replaces them.
Stylesheets on single widgets are fine.

To open the picker from a modal dialog, give it the dialog: `themes.open_picker(parent=dialog)`.

For custom painting, `themes.colors` has every calculated color as `#rrggbb`, or is `None` when
no theme is used, and `themes.corners.radius(8)` scales a corner. The signal
`themes.theme_changed` tells when to paint again.

## Your own themes

They are in `jutils/themes.json` in the config folder of the user (`~/.config` on Linux):

```json
{
  "themes": [
    {
      "name": "Forest",
      "background": "#10201a",
      "surface": "#182c24",
      "text": "#dfeee6",
      "accent": "#6fd3a0"
    }
  ]
}
```

An entry that can't be read is skipped and kept in the file. If the whole file is broken, it is
copied to `themes.json.broken-1` before a new one is written.

## Develop

```sh
uv sync
uv run examples/theme_demo.py
QT_QPA_PLATFORM=offscreen uv run pytest
uv run ruff check && uv run ruff format --check
```

## Credits

The colors of the built-in themes come from these projects. `jutils` is not affiliated with them.

- [Dracula](https://github.com/dracula/visual-studio-code)
- [Nord](https://github.com/nordtheme/nord)
- [Gruvbox](https://github.com/morhetz/gruvbox)
- [Tokyo Night](https://github.com/folke/tokyonight.nvim)
- [Catppuccin](https://github.com/catppuccin/palette)
- [Rosé Pine](https://github.com/rose-pine/neovim)
- [Everforest](https://github.com/sainnhe/everforest)
- [Monokai](https://monokai.com), as in [VS Code](https://github.com/microsoft/vscode)
- [Solarized](https://github.com/altercation/solarized)
- [GitHub Primer](https://github.com/primer/primitives)

## Licence

[WTFPL](LICENSE)
