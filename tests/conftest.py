# -*- coding: utf-8 -*-
"""Глобальные фикстуры pytest: headless SDL и полная изоляция файлов сохранений/настроек."""
from __future__ import annotations

import os
import sys
from pathlib import Path

# ВАЖНО: до первого импорта `pygame` и `game.*` выставляем headless-драйверы.
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame
import pytest

pygame.init()
pygame.display.set_mode((1280, 720))

# ---------------------------------------------------------------------------
# Ускорение сетапа: `AssetLibrary.load_all()` — ~0,7 с (декод всех PNG/спрайтов),
# т.е. почти весь boot каждого тестового `App`. Библиотека в игре только читается
# (ленивые кэши спрайтов — аддитивны), плюс `test_assets_cursors_sounds` и так
# кэшировал её сам. Поэтому один раз загружаем и переиспользуем экземпляр на процесс:
# `load_all()` у кэшированной библиотеки возвращает тот же (уже загруженный) объект.
# Это чистая тестовая оптимизация — игрового кода не трогаем.
from game.assets.sprite_lib import AssetLibrary as _AssetLibrary

_CACHED_ASSET_LIBRARY: _AssetLibrary | None = None
_ORIGINAL_LOAD_ALL = _AssetLibrary.load_all


def _load_all_cached(self, progress_cb=None):  # noqa: ANN001 — подменяем метод класса только в тестах
    global _CACHED_ASSET_LIBRARY
    if _CACHED_ASSET_LIBRARY is None:
        _ORIGINAL_LOAD_ALL(self, progress_cb=progress_cb)
        _CACHED_ASSET_LIBRARY = self
    return _CACHED_ASSET_LIBRARY


_AssetLibrary.load_all = _load_all_cached  # type: ignore[method-assign]

# Запечённая земля арены (2560×2560) — ещё ~0,35 с на каждый тест с боем: каждый тест
# получает свежую папку данных, дисковый кэш земли всегда промахивается. Печём один раз
# на процесс и предзаполняем `app._shared_ground_cache` — штатный механизм игры для
# переиспользования земли между попытками. Поверхность только читается (blit), не мутируется.
_SHARED_GROUND_CACHE = None


@pytest.fixture(autouse=True)
def isolated_save_dir(tmp_path, monkeypatch):
    """Каждый тест получает чистую временную папку `SERGEY_BOSSFIGHT_DATA_DIR` (никакого мусора между тестами)."""
    d = tmp_path / "game_data"
    d.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("SERGEY_BOSSFIGHT_DATA_DIR", str(d))
    return d


@pytest.fixture
def make_app(isolated_save_dir):
    from game.app import App
    made: list[App] = []

    def _factory(initial_scene: str | None = "menu"):
        global _SHARED_GROUND_CACHE
        a = App(data_dir=isolated_save_dir / f"run_{len(made)}", headless=True, initial_scene=initial_scene)
        if _SHARED_GROUND_CACHE is None:
            from game.game.arena import ArenaWorld

            _SHARED_GROUND_CACHE = ArenaWorld(a.assets).ground_cache
        a._shared_ground_cache = _SHARED_GROUND_CACHE
        made.append(a)
        return a

    yield _factory
    for a in made:
        try:
            a.quit()
        except Exception:
            pass


@pytest.fixture
def app(make_app):
    return make_app(initial_scene="menu")
