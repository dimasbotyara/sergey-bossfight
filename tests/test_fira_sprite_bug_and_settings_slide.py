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
        app.open_section("sounds")
        assert app._transition_mode == "fade"
        assert app._transition_t > 0.0


def test_all_seven_menu_scenes_use_slide_animation():
    """Настройки, Достижения, Статистика, Кодекс, Галерея концовок, Музей Сергея и Музей курсоров
    должны открываться и закрываться слайдом слева, а переход между ними остаётся fade."""
    sections = ("settings", "achievements", "stats", "codex", "endings", "sergey_museum", "cursors")
    expected_names = {
        "settings",
        "achievements",
        "stats",
        "codex",
        "endings_gallery",
        "sergey_museum",
        "cursors_museum",
    }
    seen_names = set()
    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene="menu")
        for sec in sections:
            app.set_scene(MainMenuScene(app))
            app.step(1.0, clear_input=False)
            app.draw()
            app.open_section(sec)
            seen_names.add(app.scene.name)
            assert app._transition_mode == "slide_in_left", f"{sec} ({app.scene.name}) did not slide in"
            assert app._transition_t > 0.0
            # Проверяем кадр в середине анимации (без ошибок):
            app._transition_t = app._transition_dur * 0.5
            app.draw()
            app.step(1.0, clear_input=False)
            app.draw()
            app.set_scene(MainMenuScene(app))
            assert app._transition_mode == "slide_out_left", f"{sec} did not slide out"
            app.step(1.0, clear_input=False)
        assert seen_names == expected_names

        # Переход напрямую между двумя слайд-сценами — мягкий fade:
        app.open_section("codex")
        app.step(1.0, clear_input=False)
        app.draw()
        app.open_section("stats")
        assert app._transition_mode == "fade"


def test_codex_achievements_stats_smooth_scroll_and_scrollbar_drag():
    """Плавный скролл колёсиком мыши и перетаскиванием ЛКМ ползунка справа в Кодексе, Достижениях и Статистике."""
    from game.core.input_state import InputState
    from game.scenes.codex_stats import AchievementsScene, CodexScene, StatsScene

    with tempfile.TemporaryDirectory() as td:
        app = App(data_dir=Path(td), auto_music=False, log_boot=False, initial_scene="menu")
        for cls in (CodexScene, AchievementsScene, StatsScene):
            scene = cls(app)
            assert scene.scrollbar.max_scroll > 50.0, f"{cls.__name__} should be scrollable"
            app.set_scene(scene)
            app.step(1.0, clear_input=False)

            # 1) Скролл колёсиком мыши: плавно движется к target_y, а не телепортируется за 1 кадр:
            inp = InputState()
            inp.wheel_y = -3
            scene.update(1.0 / 60.0, inp)
            assert scene.scrollbar.target_y > 0.0
            assert 0.0 < scene.scrollbar.scroll_y < scene.scrollbar.target_y
            for _ in range(40):
                scene.update(1.0 / 60.0, InputState())
            assert abs(scene.scrollbar.scroll_y - scene.scrollbar.target_y) < 2.0

            # 2) Перетаскивание ЛКМ за ползунок справа вниз:
            tr = scene.scrollbar.track_rect
            thumb = scene.scrollbar.thumb_rect()
            press = InputState()
            press.mouse_pos = (thumb.centerx, thumb.centery)
            press.feed_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(thumb.centerx, thumb.centery)))
            scene.update(1.0 / 60.0, press)
            assert scene.scrollbar.dragging is True

            drag_y = tr.bottom - 10
            drag_inp = InputState()
            drag_inp.held_mouse.add(1)
            drag_inp.mouse_pos = (tr.centerx, drag_y)
            scene.update(1.0 / 60.0, drag_inp)
            assert scene.scrollbar.scroll_y > scene.scrollbar.max_scroll * 0.6

            # 3) Отпускание ЛКМ завершает drag:
            rel_inp = InputState()
            rel_inp.mouse_pos = (tr.centerx, drag_y)
            rel_inp.feed_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(tr.centerx, drag_y)))
            scene.update(1.0 / 60.0, rel_inp)
            assert scene.scrollbar.dragging is False

            # 4) Рендеринг на Pixeloid и Fira Code (сверху, в середине и внизу) без ошибок:
            for font_id in ("pixeloid", "fira_code"):
                app.settings.set("font_id", font_id)
                for frac in (0.0, 0.5, 1.0):
                    scene.scrollbar.scroll_y = scene.scrollbar.target_y = scene.scrollbar.max_scroll * frac
                    app.draw()
                    app.present()

            # 5) В AchievementsScene смена фильтра сбрасывает скролл в 0:
            if isinstance(scene, AchievementsScene):
                assert scene.scrollbar.scroll_y > 0.0
                scene._cycle_filter()
                assert scene.scrollbar.scroll_y == 0.0
                assert scene.scrollbar.target_y == 0.0


def test_slide_compositor_preserves_argb_zero_alpha_and_shows_ui_mid_slide():
    """Симуляция Linux SDL 2.32 / sdl2-compat (SDL3): даже на SRCALPHA с обнулённым byte3
    numpy-композитор слайда обязан сохранить все элементы настроек и выставить A=255."""
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1920, 1080),
        )
        argb_dst = pygame.Surface((1280, 720), pygame.SRCALPHA)
        argb_dst.fill((120, 80, 200, 0))
        left_src = pygame.Surface((1280, 720), pygame.SRCALPHA)
        left_src.fill((255, 220, 100, 0))
        right_src = pygame.Surface((1280, 720), pygame.SRCALPHA)
        right_src.fill((40, 160, 220, 0))
        app._composite_slide_left(argb_dst, left_src, right_src, 640, 80, shadow_width=22)
        assert argb_dst.get_at((100, 100)) == (255, 220, 100, 255)
        assert argb_dst.get_at((1000, 100))[3] == 255
        assert argb_dst.get_at((1000, 100))[2] > 120

        # Проверка середины реального слайд-открытия настроек с Fira Code:
        app.settings.set("font_id", "fira_code")
        app.draw()
        app.present()
        app.open_settings_overlay()
        app._transition_t = app._transition_dur * 0.45  # p=0.55
        app.draw()
        app.present()
        arr = pygame.surfarray.array3d(app.screen)
        # Левые 70% кадра должны содержать реальные яркие элементы интерфейса настроек:
        left_ui = arr[:1300, 100:950, :]
        assert int((left_ui.max(axis=2) > 180).sum()) > 5000
