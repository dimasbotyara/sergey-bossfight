# -*- coding: utf-8 -*-
"""Регрессионные тесты нативного (Hi-DPI) слоя векторного текста `NativeTextOverlay`."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.app import App
from game.core.native_text import NativeTextOverlay
from game.core.utils import draw_bar, draw_round_panel, draw_text
from game.ui.modal_anim import draw_modal_veil


def test_native_text_inactive_at_1280x720():
    pygame.init()
    canvas = pygame.Surface((1280, 720))
    ov = NativeTextOverlay()
    assert ov.begin(canvas, (1280, 720), 1280) is False
    assert ov.used is False
    ov.end()


def test_native_text_renders_vector_font_at_window_res_only():
    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene=None)
        fira = app.fonts.get("fira_code", 20)
        pixel = app.fonts.get("pixeloid", 20)

        canvas = pygame.Surface((1280, 720), pygame.SRCALPHA)
        canvas.fill((0, 0, 0, 0))
        ov = NativeTextOverlay()
        assert ov.begin(canvas, (1920, 1080), 1280) is True
        try:
            # Пиксельный шрифт остаётся на 1280×720 canvas.
            draw_text(canvas, pixel, "PIXEL", (20, 20), (255, 255, 255))
            assert ov.used is False
            assert canvas.get_bounding_rect().w > 0

            # Векторный Fira Code уходит в нативный 1920×1080 оверлей.
            canvas.fill((0, 0, 0, 0))
            ret = draw_text(canvas, fira, "Fira Code 123", (100, 120), (255, 255, 255), outline=1)
            assert ov.used is True
            assert ov.surf is not None and ov.surf.get_size() == (1920, 1080)
            # Возвращаемый rect — в логических координатах 1280×720.
            assert ret.topleft == (100, 120)
            # Сам canvas не испачкан 1× копией Fira Code.
            assert canvas.get_bounding_rect().w == 0
            # В 1920×1080 слое текст реально нарисован около (150, 180).
            bb = ov.surf.get_bounding_rect()
            assert 140 <= bb.x <= 160
            assert 170 <= bb.y <= 190
        finally:
            ov.end()


def test_occlusion_and_modal_veil_dimming():
    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene=None)
        fira = app.fonts.get("fira_code", 22)
        canvas = pygame.Surface((1280, 720))
        ov = NativeTextOverlay()
        assert ov.begin(canvas, (1920, 1080), 1280) is True
        try:
            draw_text(canvas, fira, "BACK", (100, 100), (255, 255, 255))
            assert ov.surf is not None
            before = ov.surf.copy()
            # draw_modal_veil должен ослабить альфу фонового текста.
            draw_modal_veil(canvas, 160, 1.0)
            max_before = max(before.get_at((x, y)).a for x in range(150, 260, 2) for y in range(150, 190, 2))
            max_after = max(ov.surf.get_at((x, y)).a for x in range(150, 260, 2) for y in range(150, 190, 2))
            assert max_before > 180
            assert 0 < max_after < max_before * 0.55

            # Новая панель и бар должны стирать текст под собой.
            draw_text(canvas, fira, "HIDDEN", (300, 300), (255, 255, 255))
            draw_round_panel(canvas, (290, 290, 200, 60), fill=(20, 20, 30), radius=0)
            assert ov.surf.get_at((480, 460)).a == 0

            draw_text(canvas, fira, "BAR_TXT", (500, 500), (255, 255, 255))
            draw_bar(canvas, (490, 490, 200, 40), 0.5, (0, 255, 0), (10, 10, 10), radius=0)
            assert ov.surf.get_at((780, 760)).a == 0
        finally:
            ov.end()


def test_dim_reuses_one_veil_surface_and_does_not_fill_fullscreen():
    """`dim` обязан кэшировать плашку: полноэкранный fill(..., BLEND_RGBA_MULT) ронял FPS."""
    canvas = pygame.Surface((1280, 720))
    ov = NativeTextOverlay()
    assert ov.begin(canvas, (1920, 1080), 1280) is True
    try:
        ov.surf.fill((255, 255, 255, 255))
        ov.used = True
        first = ov._veil_surface(95)
        assert first is not None
        assert ov._veil_surface(95) is first, "плашка должна переиспользоваться, а не создаваться каждый кадр"
        ov.dim(160)
        assert ov._veil_surface(95) is first
        assert ov._veil_keep == 95
        # Смена уровня альфы переиспользует ту же поверхность (только перезапись пикселей).
        ov.dim(120)
        assert ov._veil_surface(135) is first
        assert ov._veil_keep == 135
        # Альфа текста действительно ослаблена (dim накапливается до следующего begin()).
        a = ov.surf.get_at((10, 10)).a
        assert 0 < a < 95
    finally:
        ov.end()


def test_app_menu_console_and_screenshot_at_1080p():
    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene="menu")
        app.settings.set("font_id", "fira_code")
        app.settings.set("smooth_scaling", False)
        app.screen = pygame.display.set_mode((1920, 1080))
        app._blit_rect = app._compute_blit_rect()

        app.draw()
        app.present()
        assert app._native_text.used is True
        assert abs(app._native_text.scale - 1.5) < 1e-4

        shot_path = app.take_screenshot("nt_test")
        shot = pygame.image.load(str(shot_path))
        assert shot.get_size() == (1920, 1080)

        # Консоль тоже рендерит Fira Code нативно.
        app.console.is_open = True
        app.console.log("Test line -> >= 123")
        app.draw()
        app.present()
        assert app._native_text.used is True
        app.console.is_open = False


def test_subtitles_use_smoothscale_not_nearest():
    src = Path("game/game/subtitles.py").read_text(encoding="utf-8")
    assert "pygame.transform.smoothscale(tmp" in src
    assert "pygame.transform.scale(tmp" not in src
