# -*- coding: utf-8 -*-
"""Цветы и трава разбросаны по ВСЕМ локациям (арена, участок, лес) — как в настоящем бою.

Раньше мимо ходили только крупные пропсы (деревья и кусты), а «цветы» жили лишь
пиксельными крапинками в запечённой траве. Теперь это настоящий мировой декор:
`MeadowLayer` с кустиками цветов и пучками травы (с покачиванием на ветру),
без коллизий и без влияния на раскладку деревьев/ящиков/бочек.
"""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import ARENA_RADIUS, MODE_ANYA
from game.game import arena as A
from game.game import forest_chase as F


# ---------------------------------------------------------------------------
# Арена (бой и сюжетка)
# ---------------------------------------------------------------------------
def test_arena_meadow_has_flowers_and_grass_all_over(app):
    ar = A.ArenaWorld(app.assets, ground_cache=app._shared_ground_cache)
    kinds = {pr.kind for pr in ar.meadow}
    assert kinds == {"flower", "grass"}, f"на арене должны быть и цветы, и трава, а есть {kinds}"
    assert len(ar.meadow) > 400, "цветов и травы на арене слишком мало — лужайка снова «лысая»"

    # Разбросаны по ВСЕМУ кругу (а не кучкой в одном месте): каждый квадрант и центр засеяны.
    quads = {0: 0, 1: 0, 2: 0, 3: 0}
    near_center = 0
    for pr in ar.meadow:
        assert math.hypot(pr.x, pr.y) <= ARENA_RADIUS, "цветок вылез за круг арены"
        quads[(0 if pr.x >= 0 else 1) + (0 if pr.y >= 0 else 2)] += 1
        if math.hypot(pr.x, pr.y) < ARENA_RADIUS * 0.35:
            near_center += 1
    assert min(quads.values()) > 50, f"квадранты засеяны неравномерно: {quads}"
    assert near_center > 40, "в центре арены (где идёт бой) цветов и травы почти нет"


def test_meadow_is_decor_only_and_does_not_touch_the_old_layout(app):
    """Луг — только визуал: не твёрдый, не мешает выталкиванию и не сдвигает старые пропсы."""
    ar = A.ArenaWorld(app.assets, ground_cache=app._shared_ground_cache)
    assert all(pr.kind not in ("tree", "bush", "crate", "barrel") for pr in ar.meadow)
    assert all(not pr.solid for pr in ar.meadow)

    # Цветы и трава НЕ попадают в список физических пропсов (коллизии/ящики/бочки — как раньше):
    prop_ids = {id(pr) for pr in ar.props}
    assert not any(id(pr) in prop_ids for pr in ar.meadow)
    assert {pr.kind for pr in ar.props} >= {"tree", "bush", "crate", "barrel", "rim_bush"}

    # Выталкивание из центра работает как раньше: луг ничего не «отбрасывает».
    out = ar.push_out(pygame.Vector2(0.0, 0.0), 16.0)
    assert out.length() < 1.0

    # Слой знает про весь луг, но рисует только видимое (пространственная сетка).
    assert len(ar.meadow_layer) == len(ar.meadow)


def test_meadow_layer_draws_only_visible_flowers_and_grass(app, monkeypatch):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.state = "fight"
    surf = pygame.Surface((1280, 720), pygame.SRCALPHA)

    drawn: list[pygame.Surface] = []
    orig = A.blit_meadow

    def spy(s, camera, image, x, y, t, phase=0.0, screen=None, **kwargs):
        drawn.append(image)
        return orig(s, camera, image, x, y, t, phase, screen, **kwargs)

    monkeypatch.setattr(A, "blit_meadow", spy)
    flowers, grass = A.meadow_decor_sprites()

    # Камера в центре арены: цветы и трава реально рисуются, и оба вида встречаются.
    b.camera.center.update(0.0, 0.0)
    b.camera.setup_surface(surf)
    drawn.clear()
    b.arena.meadow_layer.draw(surf, b.camera, 0.0)
    assert len(drawn) > 40, "в кадре нет ни цветов, ни травы"
    assert any(im in flowers for im in drawn), "не нарисовано ни одного цветка"
    assert any(im in grass for im in drawn), "не нарисовано ни одного пучка травы"

    # И рисуется МЕНЬШЕ, чем весь луг (иначе каждый кадр блитится ~900 спрайтов):
    assert len(drawn) < len(b.arena.meadow)

    # Далеко за пределами арены — пусто (никаких «висящих в воздухе» цветов).
    b.camera.center.update(9000.0, 9000.0)
    b.camera.setup_surface(surf)
    drawn.clear()
    b.arena.meadow_layer.draw(surf, b.camera, 0.0)
    assert drawn == []


# ---------------------------------------------------------------------------
# Участок дачи (сюжетка)
# ---------------------------------------------------------------------------
def test_plot_meadow_covers_whole_lawn_outside_arena():
    """Участок: цветы и трава по всей лужайке ВНЕ круга арены (в круге свой луг)."""
    rect = pygame.Rect(-2000, -1420, 4000, 3620)
    house = pygame.Rect(-160, 1440, 420, 400)
    meadow = A.build_plot_meadow(rect, avoid=(house,))
    kinds = {pr.kind for pr in meadow}
    assert kinds == {"flower", "grass"}
    assert len(meadow) > 300

    for pr in meadow:
        assert math.hypot(pr.x, pr.y) >= ARENA_RADIUS, "цветы залезли на круг арены — там свой луг"
        assert not house.collidepoint(pr.x, pr.y), "цветы выросли прямо в доме"

    # И справа от арены (у грядок), и слева (у сарая), и к дому — везде:
    assert any(pr.x > 700 for pr in meadow)
    assert any(pr.x < -700 for pr in meadow)
    assert any(pr.y > 900 for pr in meadow)      # к дому/воротам
    assert any(pr.y < -900 for pr in meadow)     # за ареной


def test_story_plot_scene_draws_meadow_layer(app, monkeypatch):
    from game.game.day1 import StoryDay1Scene
    s = StoryDay1Scene(app)
    app.set_scene(s)
    assert len(s._plot_meadow) > 200
    assert len(s.arena.meadow_layer) > 200

    drawn: list[pygame.Surface] = []
    orig = A.blit_meadow

    def spy(surf_, camera, image, x, y, t, phase=0.0, screen=None, **kwargs):
        drawn.append(image)
        return orig(surf_, camera, image, x, y, t, phase, screen, **kwargs)

    monkeypatch.setattr(A, "blit_meadow", spy)
    for _ in range(3):
        app.step(1 / 60.0)
        app.draw(app.canvas)
    assert len(drawn) > 40, "на участке сюжетки не рисуется луг"


# ---------------------------------------------------------------------------
# Лес (погоня за Святым Сахуром)
# ---------------------------------------------------------------------------
def test_forest_meadow_flowers_and_grass_beside_trail():
    kinds = {item["kind"] for item in F._MEADOW}
    assert kinds == {"flower", "grass"}
    assert len(F._MEADOW) > 200, "лес снова «лысый» — цветов и травы вдоль тропы почти нет"

    # Всё растёт ВДОЛЬ тропы (не на утоптанной середине) и не улетает в пустоту:
    for item in F._MEADOW:
        _s, dist = F.closest_s(item["pos"])
        assert dist <= F.TRAIL_HALF_WIDTH + 320.0
    assert any(F.closest_s(it["pos"])[1] < F.TRAIL_HALF_WIDTH * 1.2 for it in F._MEADOW)

    # От входа до конца тропы — по всей длине:
    s_vals = [F.closest_s(it["pos"])[0] for it in F._MEADOW]
    assert min(s_vals) < F._TOTAL * 0.1
    assert max(s_vals) > F._TOTAL * 0.9

    # Готовые пропсы луга собираются из общего пула спрайтов арены/участка:
    props = F._meadow_props()
    assert len(props) == len(F._MEADOW)
    flowers, grass = A.meadow_decor_sprites()
    assert any(pr.surf in flowers for pr in props)
    assert any(pr.surf in grass for pr in props)
    assert all(not pr.solid for pr in props)


@pytest.mark.parametrize("t", [0.0, 0.7, 1.9])
def test_meadow_sprites_sway_without_changing_size(t):
    """Покачивание не «растягивает» спрайт: размеры цветка и пучка травы постоянны."""
    flowers, grass = A.meadow_decor_sprites()
    surf = pygame.Surface((640, 360), pygame.SRCALPHA)

    class _Cam:
        zoom = 1.0

        def world_to_screen_xy(self, x, y):
            return (320, 180)

    for image in (flowers[0], grass[0]):
        before = image.get_size()
        A.blit_meadow(surf, _Cam(), image, 0.0, 0.0, t, 0.5)
        assert image.get_size() == before
