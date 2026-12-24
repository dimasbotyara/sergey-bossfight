# -*- coding: utf-8 -*-
"""Регрессионные тесты: фикс чёрных/цветных прямоугольников при Fira Code (SDL 2.32/SDL3)
и слайд-анимация открытия/закрытия меню настроек слева."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.app import App
from game.core.native_text import NativeTextOverlay
from game.core.utils import draw_text
from game.scenes.main_menu import MainMenuScene
from game.scenes.settings_menu import SettingsScene


def test_native_text_composite_preserves_argb_zero_alpha_dst():
    """Симуляция бага SDL 2.32 / sdl2-compat (SDL3): `dst` имеет `Amask != 0` и `dst_A == 0`.

    Без `BLEND_ALPHA_SDL2` обычный `dst.blit(nt.surf)` перезаписывал прозрачные пиксели
    в чёрный `(0, 0, 0)` (где `nt.surf` пуст) и в цвет текста (где FreeType оставил `(RGB, A=0)`).
    """
    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene=None)
        fira = app.fonts.get("fira_code_bold", 20)

        dst = pygame.Surface((600, 200), pygame.SRCALPHA)
        dst.fill((220, 180, 150, 0))  # например, пиксель спрайта/тени с обнулённым byte3

        canvas = pygame.Surface((400, 133))
        ov = NativeTextOverlay()
        assert ov.begin(canvas, (600, 200), 400) is True
        try:
            draw_text(canvas, fira, "Ачивки 0/51", (20, 40), (255, 194, 92))
            ov.composite_onto(dst)
        finally:
            ov.end()

        # Пустая область не должна почернеть:
        assert dst.get_at((5, 5))[:3] == (220, 180, 150)
        # Прозрачный угол вокруг текста не должен стать сплошным жёлтым прямоугольником:
        assert dst.get_at((30, 58))[:3] == (220, 180, 150)


def test_native_text_shift_x_moves_and_clears_edge():
    ov = NativeTextOverlay()
    canvas = pygame.Surface((1280, 720))
    assert ov.begin(canvas, (1920, 1080), 1280) is True
    try:
        assert ov.surf is not None
        ov.surf.fill((255, 255, 255, 255), (1000, 100, 200, 50))
        ov.used = True
        ov.shift_x(-500)
        assert ov.surf.get_at((550, 120)) == (255, 255, 255, 255)
        assert ov.surf.get_at((1050, 120)) == (0, 0, 0, 0)
        # Правая освободившаяся полоса полностью прозрачна:
        assert ov.surf.get_at((1800, 120)) == (0, 0, 0, 0)
    finally:
        ov.end()


def test_present_uses_xrgb_buffer_with_fira_code_at_hidpi():
    """При активном Fira Code на Hi-DPI `present()` собирает кадр на `_present_buf` (`Amask == 0`)."""
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1920, 1009),
        )
        app.settings.set("font_id", "fira_code")
        app.settings.set("smooth_scaling", False)
        app.settings.set("show_fps", True)
        app.draw()
        app.present()
        pbuf = getattr(app, "_present_buf", None)
        assert pbuf is not None
        assert pbuf.get_masks()[3] == 0
        # Проверяем, что заголовок «СЕРГЕЙ БОССФАЙТ» не чёрный:
        br = app._blit_rect
        sx = br.w / 1280.0
        sy = br.h / 720.0
        title_area = pbuf.subsurface(pygame.Rect(int(28 * sx), int(16 * sy), int(400 * sx), int(44 * sy)))
        non_black_gold = 0
        for y in range(0, title_area.get_height(), 3):
            for x in range(0, title_area.get_width(), 3):
                r, g, b, _ = title_area.get_at((x, y))
                if r > 200 and g > 180 and b < 160:
                    non_black_gold += 1
        assert non_black_gold > 20
        # Проверяем, что полоса под `prog_line` справа не превратилась в сплошную жёлтую заливку:
        prog_sub = pbuf.subsurface(pygame.Rect(int(920 * sx), int(68 * sy), int(320 * sx), int(14 * sy)))
        solid_yellow = 0
        total = 0
        for y in range(0, prog_sub.get_height(), 2):
            for x in range(0, prog_sub.get_width(), 2):
                r, g, b, _ = prog_sub.get_at((x, y))
                total += 1
                if r > 220 and g > 160 and b < 120:
                    solid_yellow += 1
        # Настоящий текст занимает лишь малую часть бокса (≪ 70%):
        assert solid_yellow < total * 0.45


def test_settings_slide_in_and_out_from_main_menu():
    """Открытие и закрытие настроек из главного меню использует слайд слева, а не fade."""
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1920, 1080),
        )
        app.settings.set("font_id", "fira_code")
        app.draw()
        assert app._has_drawn_frame is True

        # Открываем настройки → slide_in_left
        app.open_section("settings")
        assert isinstance(app.scene, SettingsScene)
        assert app._transition_mode == "slide_in_left"
        assert app._transition_t > 0.0
        assert app._transition_surf is not None

        # В середине слайда справа ещё виден кусок старого меню, а слева — настройки:
        app._transition_t = app._transition_dur * 0.5
        mid_in = app.draw().copy()
        assert mid_in.get_size() == (1280, 720)

        # Заканчиваем открытие:
        app.step(1.0, clear_input=False)
        assert app._transition_surf is None
        assert app._transition_mode == "fade"

        # Закрываем настройки → slide_out_left (без дублирования FPS в снимке перехода!)
        app.settings.set("show_fps", True)
        app.draw()
        app.set_scene(MainMenuScene(app))
        assert isinstance(app.scene, MainMenuScene)
        assert app._transition_mode == "slide_out_left"
        assert app._transition_t > 0.0
        assert app._transition_surf is not None
        # В правом верхнем углу `_transition_surf` (1200..1275, 4..26) не должно быть зелёных пикселей FPS:
        fps_green = 0
        for y in range(4, 26):
            for x in range(1195, 1275):
                r, g, b, _ = app._transition_surf.get_at((x, y))
                if g > 200 and r < 200 and b < 200 and (g - r) > 40:
                    fps_green += 1
        assert fps_green == 0

        app._transition_t = app._transition_dur * 0.5
        mid_out = app.draw().copy()
        assert mid_out.get_size() == (1280, 720)

        # После завершения перехода состояние сброшено:
        app.step(1.0, clear_input=False)
        assert app._transition_surf is None
        assert app._transition_mode == "fade"


def test_settings_slide_in_and_out_from_battle_pause():
    """Открытие и закрытие настроек поверх паузы боя тоже использует слайд слева."""
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1280, 720),
        )
        from game.game.battle import BattleScene
        b = BattleScene(app, mode="famsul")
        app.set_scene(b)
        b.paused = True
        app.draw()

        s = app.open_settings_overlay(b)
        assert isinstance(s, SettingsScene)
        assert app._transition_mode == "slide_in_left"
        assert app._transition_t > 0.0
        app.step(1.0, clear_input=False)

        app._close_overlay_scene()
        assert not app.scene_stack
        assert app._transition_mode == "slide_out_left"
        assert app._transition_t > 0.0
        assert b.paused is True


def test_non_settings_transition_stays_fade():
    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene="menu")
        app.draw()
        app.open_section("codex")
        assert app._transition_mode == "fade"
        assert app._transition_t > 0.0
