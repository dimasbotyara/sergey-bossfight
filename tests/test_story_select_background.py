# -*- coding: utf-8 -*-
"""Экран «Сюжет» (выбор дня): фон — аккуратная открытка с дачей.

Раньше здесь рисовалась запечённая земля АРЕНЫ (`arena.draw_ground`) на уменьшенном
зуме: сетка тайлов, швы травы и обрезанный кусок дорожки внизу — читалось как чужая
старая картинка. Теперь фон собирается из тех же функций, что и участок первого дня
(бесшовная трава, луг, ободок арены, дом, грядки, кусты), один раз и кэшируется.
"""
from __future__ import annotations

import pygame

from tests.helpers import capture_draw_calls


def _surf() -> pygame.Surface:
    return pygame.Surface((1280, 720))


def test_story_select_background_is_built_once_and_reused(app):
    s = app.start_story_scene()
    calls: list[tuple] = []
    orig = s._build_background

    def spy(size):
        calls.append(size)
        return orig(size)

    s._build_background = spy          # type: ignore[method-assign]
    first = s._background(_surf())
    second = s._background(_surf())
    assert first is second, "фон должен переиспользоваться, а не пересобираться"
    assert calls == [(1280, 720)], f"фон собрали {len(calls)} раз(а)"


def test_story_select_background_survives_reopening_the_screen(app):
    s1 = app.start_story_scene()
    bg1 = s1._background(_surf())
    s2 = app.start_story_scene()          # снова нажали «Сюжет» из меню
    s2._build_background = lambda size: (_ for _ in ()).throw(AssertionError("фон пересобрали"))  # type: ignore[method-assign]
    assert s2._background(_surf()) is bg1, "кэш фона должен жить в приложении, а не только в сцене"


def test_story_select_no_longer_draws_the_arena_ground_grid(app, monkeypatch):
    """Сетка/швы старой картинки приходили от `arena.draw_ground` — его тут быть не должно."""
    s = app.start_story_scene()
    calls = {"ground": 0, "ring": 0}
    monkeypatch.setattr(type(s.arena), "draw_ground",
                        lambda self, *a, **k: calls.__setitem__("ground", calls["ground"] + 1))
    monkeypatch.setattr(type(s.arena), "draw_ring",
                        lambda self, *a, **k: calls.__setitem__("ring", calls["ring"] + 1))
    s._bg_surf = None
    app._story_select_bg = None
    app.draw()
    assert calls["ground"] == 0, "фон снова рисует землю арены (сетка тайлов вернулась)"
    assert calls["ring"] == 1, "ободок арены в фоне пропал"


def test_story_select_background_shows_the_house_in_the_top_band(app):
    """Дом — в верхней полосе между шапкой и карточками: крыша красная, не трава."""
    s = app.start_story_scene()
    bg = s._background(_surf())
    r, g, b = bg.get_at((640, 150))[:3]
    assert r > g + 25 and r > b + 25, f"на месте дома не крыша, а пиксель {(r, g, b)}"
    # И под домом уже трава, а не «висящий» дом до самого низа:
    r2, g2, b2 = bg.get_at((640, 300))[:3]
    assert g2 > r2, f"под домом должна быть трава, а там {(r2, g2, b2)}"


def test_story_hint_moved_below_the_cards(app):
    """Подсказка про очередь дней больше не ложится на крышу дома."""
    s = app.start_story_scene()
    with capture_draw_calls() as calls:
        app.draw()
    hint = [pos for text, pos in calls if "Дни проходятся строго по очереди" in text]
    assert hint, "подсказка про очередь дней пропала"
    cards_bottom = max(btn.rect.bottom for btn in s.day_buttons)
    assert hint[-1][1] > cards_bottom, f"подсказка снова поверх карточек/дома: y={hint[-1][1]}"
