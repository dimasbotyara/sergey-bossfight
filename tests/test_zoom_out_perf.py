# -*- coding: utf-8 -*-
"""Просадка FPS при отдалении камеры (Shift).

Баг, который эти тесты стерегут: при `zoom = 0.5` на экран попадает вчетверо
больше мира, а отрисовка каждый кадр заново масштабировала полноэкранный кусок
земли, заново склеивала ~900 плиток травы и заново считала `smoothscale` для
каждого цветка (600+ вызовов). Кадр становился вдвое дороже обычного — FPS
проседал. Здесь проверяется, что дорогие вещи кэшируются, а не считаются
каждый кадр.
"""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA
from game.game import arena as A


class _Cam:
    """Мини-камера: центр в нуле, масштаб задаётся полем `zoom`."""

    def __init__(self, zoom: float, size=(1280, 720)) -> None:
        self.zoom = float(zoom)
        self.sw, self.sh = size
        self.center = pygame.Vector2(0.0, 0.0)
        self.drift = pygame.Vector2(0.0, 0.0)
        self.offset = pygame.Vector2(0.0, 0.0)

    def world_to_screen_xy(self, x, y):
        return (int(round((x - self.center.x) * self.zoom + self.sw * 0.5)),
                int(round((y - self.center.y) * self.zoom + self.sh * 0.5)))

    def screen_to_world_xy(self, sx, sy):
        return ((sx - self.sw * 0.5) / self.zoom + self.center.x,
                (sy - self.sh * 0.5) / self.zoom + self.center.y)


# ---------------------------------------------------------------------------
# Трава: блок плиток вместо сотен блитов
# ---------------------------------------------------------------------------
def test_grass_tiles_are_glued_into_cached_blocks():
    tile = pygame.Surface((64, 64))
    tile.fill((64, 108, 52))
    cache: dict = {}
    block_a = A._grass_block(cache, tile, 32, 32)
    block_b = A._grass_block(cache, tile, 32, 32)
    assert block_a is block_b, "блок плиток должен кэшироваться, а не собираться заново"
    assert block_a.get_size() == (32 * A.GRASS_BLOCK_REPS, 32 * A.GRASS_BLOCK_REPS)


def test_grass_everywhere_reuses_zoom_scaled_tile_and_block():
    tile = pygame.Surface((64, 64))
    tile.fill((64, 108, 52))
    surf = pygame.Surface((1280, 720))
    cache: dict = {}
    cam = _Cam(0.5)
    A.draw_grass_everywhere(surf, cam, tile, cache)
    first_blocks = dict(cache["blocks"])
    first_scaled = dict(cache["scaled"])
    assert first_blocks and first_scaled
    A.draw_grass_everywhere(surf, cam, tile, cache)
    # Второй кадр с тем же зумом ничего не пересобирает:
    assert dict(cache["blocks"]) == first_blocks
    assert dict(cache["scaled"]) == first_scaled


# ---------------------------------------------------------------------------
# Земля: масштабируется один раз на зум, а не каждый кадр
# ---------------------------------------------------------------------------
def test_ground_is_scaled_once_per_zoom(app, monkeypatch):
    ar = A.ArenaWorld(app.assets)
    surf = pygame.Surface((1280, 720))
    cam = _Cam(0.5)
    calls = {"n": 0}
    orig_scale = pygame.transform.scale

    def spy_scale(img, size):
        calls["n"] += 1
        return orig_scale(img, size)

    monkeypatch.setattr(pygame.transform, "scale", spy_scale)

    ar.draw_ground(surf, cam, clear=False)
    first = calls["n"]
    assert first >= 1, "первый кадр обязан построить масштабированную землю"
    # Дальше — только блиты: ни одного нового масштабирования полноэкранного куска.
    for _ in range(5):
        ar.draw_ground(surf, cam, clear=False)
    assert calls["n"] == first, "земля масштабируется каждый кадр — это и роняло FPS"

    # Кэш живёт по размеру в пикселях: один зум — одна отмасштабированная земля.
    assert len(ar._ground_scaled_circle) == 1


def test_ground_zoom_cache_key_is_pixel_size(app):
    ar = A.ArenaWorld(app.assets)
    surf = pygame.Surface((1280, 720))
    cam = _Cam(0.5)
    ar.draw_ground(surf, cam, clear=True)
    sizes = list(ar._ground_scaled)
    assert sizes == [1280], f"ожидался один кэш на зум 0.5 (1280 px), а получили {sizes}"
    ar.draw_ground(surf, cam, clear=True)
    assert list(ar._ground_scaled) == sizes, "кэш земли не должен расти на каждом кадре"


# ---------------------------------------------------------------------------
# Пропсы: масштаб спрайта запоминается на самом пропе
# ---------------------------------------------------------------------------
def test_prop_zoom_image_is_cached_on_the_prop(monkeypatch):
    src = pygame.Surface((80, 120), pygame.SRCALPHA)
    pr = A.Prop("tree", 0.0, 0.0, src)
    calls = {"n": 0}
    orig = A.get_smooth_scaled

    def spy(surf, size):
        calls["n"] += 1
        return orig(surf, size)

    monkeypatch.setattr(A, "get_smooth_scaled", spy)

    first = A.prop_zoom_image(pr, 0.5)
    second = A.prop_zoom_image(pr, 0.5)
    assert first is second
    assert first.get_size() == (40, 60)
    assert calls["n"] == 1, "спрайт пропа масштабируется заново каждый кадр"
    # Без зума возвращается исходник (никакого копирования).
    assert A.prop_zoom_image(pr, 1.0) is src


def test_meadow_scales_each_sprite_once_per_frame(app, monkeypatch):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.state = "fight"
    surf = pygame.Surface((1280, 720), pygame.SRCALPHA)
    b.camera.center.update(0.0, 0.0)
    b.camera.setup_surface(surf)
    b.camera.zoom_factor = 0.5
    b.camera.zoom = b.camera.base_zoom * 0.5

    calls = {"n": 0}
    orig = A.zoom_scaled

    def spy(image, zoom):
        calls["n"] += 1
        return orig(image, zoom)

    monkeypatch.setattr(A, "zoom_scaled", spy)
    drawn = {"n": 0}
    orig_blit = A.blit_meadow

    def spy_blit(s, camera, image, x, y, t, phase=0.0, screen=None, scaled=None):
        drawn["n"] += 1
        assert scaled is not None, "луг должен передавать уже масштабированный спрайт"
        return orig_blit(s, camera, image, x, y, t, phase, screen, scaled)

    monkeypatch.setattr(A, "blit_meadow", spy_blit)

    b.arena.meadow_layer.draw(surf, b.camera, 0.0)
    assert drawn["n"] > 40, "на экране должно быть много цветов и травы"
    assert calls["n"] <= 20, (
        f"zoom_scaled вызван {calls['n']} раз за кадр — спрайты луга масштабируются "
        "по одному разу на уникальную картинку, а не на каждый цветок"
    )
