"""The themes that come with the package, from ``builtin.json``.

The colors are the ones each theme's own project publishes. An id is saved in the settings of
the apps, so never change or reuse one.
"""

import json
from importlib.resources import files

from .model import Theme


def _load() -> tuple[Theme, ...]:
    text = files(__package__).joinpath("builtin.json").read_text(encoding="utf-8")
    return tuple(Theme(**entry) for entry in json.loads(text)["themes"])


BUILTIN_THEMES = _load()
