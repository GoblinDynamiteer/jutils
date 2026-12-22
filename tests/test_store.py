import json

import pytest
from PySide6.QtCore import QLockFile

from jutils.theme import Theme, ThemeStore, ThemeStoreError
from jutils.theme import store as store_module

FOREST = Theme("Forest", "#10201a", "#182c24", "#dfeee6", "#6fd3a0")
ENTRY = {
    "name": "Forest",
    "background": "#10201a",
    "surface": "#182c24",
    "text": "#dfeee6",
    "accent": "#6fd3a0",
}


def write(store, content):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content)
    store.path.write_text(text, encoding="utf-8")


def read(store):
    return json.loads(store.path.read_text(encoding="utf-8"))


def test_missing_file(store):
    assert store.load() == []
    assert not store.path.exists()


def test_round_trip_for_another_app(store):
    saved = store.save(FOREST)
    assert saved.is_custom
    assert ThemeStore(store.path).load() == [saved]


def test_save_again_replaces(store):
    saved = store.save(FOREST)
    renamed = Theme("Wood", "#000000", "#111111", "#ffffff", "#ff0000", id=saved.id)
    store.save(renamed)
    assert store.load() == [renamed]


def test_delete(store):
    first, second = store.save(FOREST), store.save(FOREST)
    store.delete(first.id)
    assert store.load() == [second]


@pytest.mark.parametrize("content", ["{ not json", "[]", '{"themes": 5}', "\x00", "[" * 100_000])
def test_broken_file_is_copied_aside(store, content):
    write(store, content)
    assert store.load() == []
    saved = store.save(FOREST)
    assert store.load() == [saved]
    backup = store.path.with_name("themes.json.broken-1")
    assert backup.read_text(encoding="utf-8") == content


def test_broken_entries_are_skipped_but_kept(store):
    broken = [
        7,
        None,
        {"name": "No colors"},
        ENTRY | {"id": "user-x", "text": "red"},
        ENTRY | {"id": 5},
    ]
    write(store, {"themes": [*broken, ENTRY | {"id": "user-ok", "note": "mine"}], "extra": 1})
    assert [theme.id for theme in store.load()] == ["user-ok"]
    store.save(FOREST)
    document = read(store)
    assert document["extra"] == 1
    assert document["themes"][: len(broken)] == broken
    assert document["themes"][len(broken)]["note"] == "mine"


def test_entry_written_by_hand_without_an_id(store):
    write(store, {"themes": [ENTRY]})
    [theme] = store.load()
    store.save(Theme("Renamed", *("#000000",) * 2, *("#ffffff",) * 2, id=theme.id))
    assert [(t.id, t.name) for t in store.load()] == [(theme.id, "Renamed")]


def test_symlink_stays_a_symlink(store, tmp_path):
    target = tmp_path / "real.json"
    target.write_text('{"themes": []}', encoding="utf-8")
    store.path.parent.mkdir(parents=True)
    store.path.symlink_to(target)
    store.save(FOREST)
    assert store.path.is_symlink()
    assert len(json.loads(target.read_text(encoding="utf-8"))["themes"]) == 1


def test_locked_file_gives_a_clear_error(store, monkeypatch):
    monkeypatch.setattr(store_module, "_LOCK_TIMEOUT_MS", 10)
    store.save(FOREST)
    lock = QLockFile(f"{store.path}.lock")
    assert lock.tryLock(0)
    with pytest.raises(ThemeStoreError):
        store.save(FOREST)
    lock.unlock()
    assert len(store.load()) == 1


def test_folder_that_cannot_be_made(tmp_path):
    (tmp_path / "file").write_text("")
    with pytest.raises(ThemeStoreError):
        ThemeStore(tmp_path / "file" / "themes.json").save(FOREST)
