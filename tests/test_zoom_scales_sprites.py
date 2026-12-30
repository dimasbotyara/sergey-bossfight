# -*- coding: utf-8 -*-
"""Shift-отдаление камеры уменьшает ВЕСЬ мир, включая спрайты объектов.

Баг, который эти тесты стерегут: камера отдалялась (координаты и земля
масштабировались через `camera.zoom`), а спрайты — игрок, деревья, кусты,
цветы, Сергей — блитились в натуральную величину. Из-за этого при отдалении
мир сжимался, а объекты оставались того же размера и выглядели так, будто
они «увеличились». День 3 сюжетки и магазин всегда работали правильно, потому
что там мир рисуется в увеличенный вьюпорт и уменьшается целиком.
"""
from __future__ import annotations

import pygame
import pytest

from game.core.camera import Camera
from game.core.config import MODE_ANYA
from game.core.input_state import InputState
from game.core.utils import zoom_scaled
from game.game import arena as A
from game.game import battle as B
from game.game import day1 as D1
from game.game import day2 as D2


def _hold_shift(frames: int = 24) -> InputState:
    inp = InputState()
    inp.held_scancodes.add(pygame.KSCAN_LSHIFT)
    return inp


def _release_shift(frames: int = 24) -> InputState:
    return InputState()


# ---------------------------------------------------------------------------
# Базовый помощник
# ---------------------------------------------------------------------------
def test_zoom_scaled_shrinks_and_reuses_the_source_surface():
    src = pygame.Surface((64, 48), pygame.SRCALPHA)
    assert zoom_scaled(src, 1.0) is src, "без зума поверхность не должна копироваться"
    half = zoom_scaled(src, 0.5)
    assert half.get_size() == (32, 24)
    assert zoom_scaled(src, 0.5) is half, "масштаб должен кэшироваться, а не считаться каждый кадр"
    # Мусорные значения не должны ломать отрисовку:
    assert zoom_scaled(src, 0.0) is src
    assert zoom_scaled(src, float("nan")) is src


# ---------------------------------------------------------------------------
# Цветы и трава (общий слой луга: сюжетка, бой, туториал)
# ---------------------------------------------------------------------------
def test_meadow_flowers_and_grass_shrink_with_the_camera(monkeypatch):
    flowers, _grass = A.meadow_decor_sprites()
    image = flowers[0]
    surf = pygame.Surface((640, 360), pygame.SRCALPHA)

    seen: list[tuple[tuple[int, int], tuple[int, int]]] = []
    orig = A.zoom_scaled

    def spy(source, zoom):
        out = orig(source, zoom)
        seen.append((source.get_size(), out.get_size()))
        return out

    monkeypatch.setattr(A, "zoom_scaled", spy)

    class _Cam:
        zoom = 0.5

        def world_to_screen_xy(self, x, y):
            return (320, 180)

    A.blit_meadow(surf, _Cam(), image, 0.0, 0.0, 0.0, 0.5)

    assert seen, "цветок вообще не нарисовался"
    src_size, out_size = seen[-1]
    assert out_size == (max(1, round(src_size[0] * 0.5)), max(1, round(src_size[1] * 0.5))), \
        "цветок не уменьшился вместе с камерой"


# ---------------------------------------------------------------------------
# Сюжетные дни: игрок, пропсы (деревья/кусты) и Сергей
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("module, scene_type", [(D1, D1.StoryDay1Scene), (D2, D2.StoryDay2Scene)])
def test_story_day_sprites_are_scaled_by_camera_zoom(app, monkeypatch, module, scene_type):
    scene = scene_type(app)
    app.set_scene(scene)
    surf = app.canvas

    scaled: list[tuple[tuple[int, int], float]] = []
    orig = module.zoom_scaled

    def spy(image, zoom):
        scaled.append((image.get_size(), float(zoom)))
        return orig(image, zoom)

    monkeypatch.setattr(module, "zoom_scaled", spy)

    # Без Shift всё рисуется в натуральную величину (зум 1.0 → без масштабирования).
    for _ in range(3):
        scene.update(1 / 60.0, _release_shift())
        scene.draw(surf)
    assert scaled, "спрайты вообще не проходят через масштабирование камеры"

    # Зажимаем Shift: камера отъезжает, спрайты обязаны уменьшаться.
    for _ in range(24):
        scene.update(1 / 60.0, _hold_shift())
    assert scene.camera.zoom_factor < 0.6
    scaled.clear()
    scene.draw(surf)

    assert any(z < 0.9 for _sz, z in scaled), "при Shift-отдалении спрайты не масштабируются камерой"


# ---------------------------------------------------------------------------
# Бой: игрок, Сергей, пропсы и снаряды
# ---------------------------------------------------------------------------
def test_battle_actors_and_props_shrink_with_camera_zoom(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.boss_stun = 10.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    b.state = "fight"
    surf = app.canvas

    b.camera.setup_surface(surf)
    b.camera.zoom_factor = 1.0
    b.camera.zoom = b.camera.base_zoom
    b.update(1 / 120.0, _release_shift())
    b.draw(surf)
    player_full = b._last_player_rect.height
    boss_full = b._last_boss_rect.height
    assert player_full > 0 and boss_full > 0

    inp = _hold_shift()
    for _ in range(30):
        b.update(1 / 60.0, inp)
    assert b.camera.zoom_factor == pytest.approx(0.5, abs=0.02)
    b.draw(surf)

    assert b._last_player_rect.height == pytest.approx(player_full * 0.5, abs=3), \
        "димас не уменьшился вместе с камерой"
    assert b._last_boss_rect.height == pytest.approx(boss_full * 0.5, abs=3), \
        "Сергей не уменьшился вместе с камерой"

    # Отпускаем Shift — размеры возвращаются к обычным.
    for _ in range(30):
        b.update(1 / 60.0, _release_shift())
    b.draw(surf)
    assert b._last_player_rect.height == pytest.approx(player_full, abs=3)
    assert b._last_boss_rect.height == pytest.approx(boss_full, abs=3)


def test_camera_zoom_keeps_interface_untouched(app):
    """Сам интерфейс бою не масштабируется: меняется только мир."""
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.boss_stun = 10.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    b.state = "fight"
    cam: Camera = b.camera
    cam.setup_surface(app.canvas)
    normal = cam.zoom
    for _ in range(30):
        b.update(1 / 60.0, _hold_shift())
    assert cam.zoom == pytest.approx(normal * 0.5, abs=0.02)
    # `sw/sh` — размер холста (интерфейса), а не мира:
    assert (cam.sw, cam.sh) == app.canvas.get_size()
    assert B is not None
