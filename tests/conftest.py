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
        a = App(data_dir=isolated_save_dir / f"run_{len(made)}", headless=True, initial_scene=initial_scene)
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
