# -*- coding: utf-8 -*-
"""Чёткие пиксельные шрифты и разрешение экрана (авто по монитору + ручной выбор)."""
from __future__ import annotations

import json

import numpy as np
import pygame
import pytest

from game.core import pixel_font
from game.core.config import FONT_BOLD_FACE, FONT_FACES, FONT_OPTIONS, asset
from game.core.display import auto_window_size, resolution_options
from game.core.pixel_font import PIXEL_GRIDS, PixelFont, SharpFont, load_font, snap_pixel_size
from game.core.settings import SettingsManager

TEXT = "Сергей Боссфайт: Ёж, «щи» и 4800 HP — ДОМ у МЫШИ!"


def _pixel_font_paths():
    return [p for p in (asset(*path) for path in FONT_FACES.values()) if p.name in PIXEL_GRIDS]


def test_interface_fonts_are_pixel_fonts(app):
    assert app.settings.get("font_id") == "pixeloid"
    assert len(_pixel_font_paths()) == 2
    assert "fira_code" in FONT_OPTIONS
    assert isinstance(app.fonts.current(13), PixelFont)
    assert isinstance(app.fonts.current(22, bold=True), PixelFont)


def test_bold_faces_are_not_selectable_but_used_for_headings(app):
    # Жирные начертания не выбираются в настройках, но подставляются для заголовков.
    assert "pixeloid_bold" not in FONT_OPTIONS and "departure" not in FONT_OPTIONS
    assert FONT_BOLD_FACE == {"pixeloid": "pixeloid_bold", "fira_code": "fira_code_bold"}
    assert asset(*FONT_FACES["fira_code_bold"]).name == "FiraCode-Bold.ttf"
    assert asset(*FONT_FACES["fira_code_bold"]).exists()
    app.settings.set("font_id", "fira_code")
    assert app.fonts.current(20, bold=True).__dict__.get("_path") == str(asset(*FONT_FACES["fira_code_bold"]))
    app.settings.set("font_id", "pixeloid")
    assert app.fonts.current(20, bold=True).__dict__.get("_path") == str(asset(*FONT_FACES["pixeloid_bold"]))
    app.settings.set("font_id", "pixeloid")


def test_fira_code_font_option_and_settings_tab(app):
    assert app.settings.get("font_id") == "pixeloid"
    fc_path = asset(*FONT_OPTIONS["fira_code"]["path"])
    assert fc_path.exists()
    fc_font = app.fonts.get("fira_code", 18)
    assert isinstance(fc_font, SharpFont) and not isinstance(fc_font, PixelFont)
    assert all(m is not None for m in fc_font.metrics("Сергей Ёж ЩЪЫ Fira Code -> == !="))

    # Проверяем вкладку «Тема»: выпадающий список шрифтов помещается в 1280px и переключает font_id.
    scene = app.open_section("settings")
    next(b for b in scene.tab_buttons if b.id == "set_tab_4").callback()
    font_dd = next(d for d in scene.dropdowns if d.id == "font_dropdown")
    assert [v for v, _ in font_dd.options] == list(FONT_OPTIONS.keys())
    assert 0 <= font_dd.rect.left and font_dd.rect.right <= 1280
    fc_idx = next(i for i, (v, _) in enumerate(font_dd.options) if v == "fira_code")
    font_dd.open()
    scene.draw(app.canvas)
    font_dd.select_index(fc_idx)
    assert app.settings.get("font_id") == "fira_code"
    assert isinstance(app.fonts.current(16), SharpFont)
    assert not isinstance(app.fonts.current(16), PixelFont)
    # Возврат к шрифту по умолчанию
    px_idx = next(i for i, (v, _) in enumerate(font_dd.options) if v == "pixeloid")
    font_dd.select_index(px_idx)
    assert app.settings.get("font_id") == "pixeloid"


@pytest.mark.parametrize("size", [10, 13, 14, 16, 22, 28, 48])
def test_pixel_text_has_no_gray_edges_and_keeps_layout(size):
    for path in _pixel_font_paths():
        grid = PIXEL_GRIDS[path.name]
        font = load_font(path, size)
        plain = pygame.font.Font(str(path), snap_pixel_size(size, grid))   # шрифт берётся уже на кратном кегле
        image = font.render(TEXT, True, (255, 240, 230))        # просим сглаживание, как вся игра
        alpha = pygame.surfarray.array_alpha(image)
        assert set(np.unique(alpha)) == {0, 255}                # никаких серых краёв
        assert font.size(TEXT) == plain.size(TEXT)              # вёрстка не поехала
        # В pygame-ce/SDL_ttf на Windows `Font.render()` может добавлять снизу одну
        # пустую строку, хотя `Font.size()` возвращает высоту самой вёрстки.
        assert image.get_size() == font.size(TEXT)


@pytest.mark.parametrize("requested, expected", [(8, 9), (10, 9), (11, 9), (12, 18), (13, 18), (14, 18), (16, 18), (22, 18), (23, 27), (48, 45)])
def test_pixel_sizes_snap_to_nearest_grid_multiple(requested, expected):
    assert snap_pixel_size(requested, 9) == expected


@pytest.mark.parametrize("size", range(8, 61))
def test_every_pixel_font_size_has_integer_scale(size):
    for path in _pixel_font_paths():
        font = load_font(path, size)
        assert font.px_size % PIXEL_GRIDS[path.name] == 0
        assert font._scale == font.px_size // PIXEL_GRIDS[path.name]
        assert font._row_edges is not None


def test_native_size_matches_freetype_pixel_for_pixel():
    for path in _pixel_font_paths():
        size = PIXEL_GRIDS[path.name] * 2
        image = load_font(path, size).render(TEXT, True, (255, 255, 255))
        reference = pygame.font.Font(str(path), size).render(TEXT, False, (255, 255, 255), (0, 0, 0))
        actual_mask = pygame.surfarray.array_alpha(image) > 127
        reference_mask = pygame.surfarray.array3d(reference)[:, :, 0] > 127
        # Некоторые сборки SDL_ttf на Windows добавляют в конец поверхности одну
        # пустую строку. Дополняем меньшую маску только справа/снизу прозрачностью:
        # координаты и все нарисованные пиксели по-прежнему должны совпадать точно.
        shape = tuple(max(a, b) for a, b in zip(actual_mask.shape, reference_mask.shape))
        actual_mask = np.pad(actual_mask, tuple((0, n - s) for s, n in zip(actual_mask.shape, shape)))
        reference_mask = np.pad(reference_mask, tuple((0, n - s) for s, n in zip(reference_mask.shape, shape)))
        if getattr(pygame, "IS_CE", False):
            # pygame-ce/SDL_ttf иначе ставит значки краткости Й/й (на пиксель в
            # верхних строках), чем при извлечении сетки 9pt: нативный рендер при
            # этом не должен отличаться от эталона нигде, кроме этих верхних строк,
            # и лишь на несколько пикселей. Тело букв обязано совпадать точно.
            points = np.argwhere(actual_mask != reference_mask)
            assert len(points) <= 64
            assert all(int(y) < 3 for _x, y in points)
        else:
            assert np.array_equal(actual_mask, reference_mask)


def test_rendered_surface_is_a_private_copy():
    font = load_font(_pixel_font_paths()[0], 14)
    first = font.render("Щит", True, (255, 255, 255))
    first.fill((0, 0, 0, 0))
    assert pygame.surfarray.array_alpha(font.render("Щит", True, (255, 255, 255))).any()


def test_line_cache_is_bounded_by_memory(monkeypatch):
    """Реплики печатаются по буквам: старые строки должны вытесняться, а не копиться."""
    cache = pixel_font._LineCache(200_000)
    monkeypatch.setattr(pixel_font, "_CACHE", cache)
    font = load_font(_pixel_font_paths()[0], 22)
    for n in range(200):
        font.render(f"реплика номер {n}", True, (255, 255, 255))
    assert cache.used == sum(cost for _value, cost in cache.items.values())
    assert 0 < cache.used <= cache.budget


@pytest.mark.parametrize("desktop, expected", [
    ((1920, 1080), (1600, 900)),
    ((2560, 1440), (1920, 1080)),
    ((3840, 2160), (2560, 1440)),
    ((1920, 1200), (1920, 1080)),
    ((1366, 768), (1280, 720)),
    ((1280, 1024), (1280, 720)),
    ((1024, 768), (1024, 576)),
])
def test_auto_window_size_follows_monitor(desktop, expected):
    assert auto_window_size(desktop) == expected


def test_auto_window_size_respects_usable_area():
    # Windows 1920×1080 с масштабом 150%: крупная панель задач и заголовок.
    assert auto_window_size((1920, 1080), usable=(1920, 920)) == (1600, 900)
    assert auto_window_size((1920, 1080), usable=(1920, 880)) == (1280, 720)


def test_resolution_options_contain_monitor_and_current_choice():
    options = resolution_options([(1920, 1200)], (1700, 956))
    assert (1920, 1200) in options and (1700, 956) in options and (2560, 1440) not in options


@pytest.mark.parametrize("saved, auto", [
    (None, True),
    ({"resolution": [1280, 720]}, True),
    ({"resolution": [1600, 900]}, False),
    ({"resolution": [1280, 720], "resolution_auto": False}, False),
    ({"resolution": [1600, 900], "resolution_auto": True}, True),
])
def test_old_settings_keep_a_custom_resolution(tmp_path, saved, auto):
    path = tmp_path / "settings.json"
    if saved is not None:
        path.write_text(json.dumps(saved), encoding="utf-8")
    assert SettingsManager(path=path).get("resolution_auto") is auto


@pytest.fixture
def monitor(app, monkeypatch):
    """Приложение «на настоящем мониторе» 1920×1080."""
    monkeypatch.setattr(app, "headless", False)
    monkeypatch.setattr(app, "_desktop_size", lambda fallback=(1280, 720): (1920, 1080))
    return app


def test_window_size_per_mode(monitor):
    st = monitor.settings
    for mode, size in (("windowed", (1600, 900)), ("fullscreen", (1920, 1080)), ("borderless", (1920, 1080))):
        st.data["display_mode"] = mode
        assert monitor.apply_display_settings()
        assert monitor.screen.get_size() == size
    st.data.update(display_mode="windowed", resolution_auto=False, resolution=[1366, 768])
    assert monitor.apply_display_settings() and monitor.screen.get_size() == (1366, 768)


def test_dragging_the_window_keeps_that_size(monitor):
    monitor.settings.data["display_mode"] = "windowed"
    monitor.apply_display_settings()
    # Событие о прежнем размере (эхо set_mode) ничего не меняет:
    pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, size=(1600, 900), w=1600, h=900))
    monitor.handle_window_events()
    assert monitor.settings.get("resolution_auto") is True
    pygame.display.set_mode((1500, 850), pygame.RESIZABLE)     # так делает система, когда тянут за край
    pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, size=(1500, 850), w=1500, h=850))
    monitor.handle_window_events()
    assert monitor.settings.get("resolution_auto") is False
    assert monitor.settings.get("resolution") == [1500, 850]


def test_resolution_overlay_returns_to_auto_and_closes_on_escape(monitor):
    scene = monitor.open_section("settings")
    next(b for b in scene.tab_buttons if b.id == "set_tab_3").callback()
    button = next(b for b in scene.body_buttons if b.id == "graphics_resolution")

    button.callback()
    scene.resolution_overlay.size_buttons[(1280, 720)].callback()
    assert monitor.settings.get("resolution_auto") is False
    assert monitor.screen.get_size() == (1280, 720)

    button.callback()
    scene.resolution_overlay.auto_button.callback()
    assert monitor.settings.get("resolution_auto") is True
    assert monitor.screen.get_size() == (1600, 900)

    scene.update(1 / 60, monitor.input)
    assert scene.resolution_overlay is None
    button.callback()
    monitor.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    scene.update(1 / 60, monitor.input)
    assert scene.resolution_overlay is None and monitor.scene is scene


def test_shrunk_window_still_presents(monitor):
    monitor.settings.data.update(display_mode="windowed", resolution_auto=False, resolution=[960, 540])
    monitor.apply_display_settings()
    monitor.step(1 / 60)
    monitor.draw(monitor.canvas)
    monitor.present()
    assert monitor.screen.get_size() == (960, 540)
