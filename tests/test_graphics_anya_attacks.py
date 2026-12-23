# -*- coding: utf-8 -*-
"""Проверки графики, миграции кодекса и новых атак-компаньонов Ани."""
from __future__ import annotations

import json

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.core.save_manager import ProfileData
from game.core.settings import SettingsManager
from game.data.codex_data import CODEX_MAP
from game.scenes.settings_menu import FPS_OPTIONS


def test_graphics_tab_exposes_modes_resolution_fps_and_scaling(app, monkeypatch):
    scene = app.open_section("settings")
    assert len(scene.tab_buttons) == 5
    graphics_tab = next(b for b in scene.tab_buttons if b.id == "set_tab_3")
    graphics_tab.callback()
    assert scene.tab == 3

    ids = {b.id for b in scene.body_buttons}
    assert {
        "graphics_mode_windowed", "graphics_mode_fullscreen", "graphics_mode_borderless",
        "graphics_resolution",
        "graphics_fps_prev", "graphics_fps_next", "graphics_vsync", "graphics_hw_accel",
        "graphics_smooth_scaling", "graphics_show_fps",
    } <= ids
    scene.draw(app.canvas)

    # SDL dummy не всегда возвращает оконные флаги через Surface.get_flags(), поэтому проверяем
    # именно те флаги, с которыми App вызывает pygame.display.set_mode.
    original_set_mode = pygame.display.set_mode
    set_mode_calls = []

    def set_mode_spy(size, flags=0, *args, **kwargs):
        set_mode_calls.append((tuple(size), flags, kwargs.get("vsync")))
        return original_set_mode(size, flags, *args, **kwargs)

    monkeypatch.setattr(pygame.display, "set_mode", set_mode_spy)

    # Все три режима применяются немедленно и обновляют совместимый fullscreen-флаг.
    for mode, expected_flag in (
        ("borderless", pygame.NOFRAME),
        ("fullscreen", pygame.FULLSCREEN),
        ("windowed", pygame.RESIZABLE),
    ):
        button = next(b for b in scene.body_buttons if b.id == f"graphics_mode_{mode}")
        button.callback()
        assert app.settings.get("display_mode") == mode
        assert app.settings.get("fullscreen") is (mode == "fullscreen")
        assert set_mode_calls[-1][1] & expected_flag

    assert app.settings.get("fps_limit") == 0
    fps_button = next(b for b in scene.body_buttons if b.id == "graphics_fps_next")
    fps_button.callback()
    assert app.settings.get("fps_limit") == 30
    assert app.settings.get("fps_limit") in FPS_OPTIONS

    assert app.settings.get("vsync") is False
    vsync_button = next(b for b in scene.body_buttons if b.id == "graphics_vsync")
    vsync_button.callback()
    assert app.settings.get("vsync") is True
    assert set_mode_calls[-1][2] == 1
    vsync_button.callback()
    assert app.settings.get("vsync") is False
    assert set_mode_calls[-1][2] == 0

    resolutions = scene._available_resolutions()
    next(b for b in scene.body_buttons if b.id == "graphics_resolution").callback()
    overlay = scene.resolution_overlay
    assert overlay is not None and set(overlay.size_buttons) <= set(resolutions)
    scene.draw(app.canvas)
    picked = next(size for size in overlay.size_buttons if size != tuple(app.settings.get("resolution")))
    overlay.size_buttons[picked].callback()
    scene.update(1 / 60, app.input)
    assert scene.resolution_overlay is None
    assert tuple(app.settings.get("resolution")) == picked
    assert app.settings.get("resolution_auto") is False
    assert set_mode_calls[-1][0] == picked

    next(b for b in scene.body_buttons if b.id == "graphics_smooth_scaling").callback()
    next(b for b in scene.body_buttons if b.id == "graphics_show_fps").callback()
    assert app.settings.get("smooth_scaling") is True
    assert app.settings.get("show_fps") is True


def test_graphics_settings_migrate_old_fullscreen_and_sanitize_values(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({
        "fullscreen": True,
        "resolution": "1600x900",
        "fps_limit": 9999,
    }), encoding="utf-8")
    settings = SettingsManager(path=path)
    assert settings.get("display_mode") == "fullscreen"
    assert settings.get("fullscreen") is True
    assert settings.get("resolution") == [1600, 900]
    assert settings.get("fps_limit") == 360

    settings.data["display_mode"] = "broken-mode"
    settings.data["resolution"] = [100, "not a number"]
    settings.data["fps_limit"] = -20
    settings.save()
    reloaded = SettingsManager(path=path)
    assert reloaded.get("display_mode") == "windowed"
    assert reloaded.get("resolution") == [1280, 720]
    assert reloaded.get("fps_limit") == 15
    assert reloaded.get("vsync") is False


def test_vsync_fallback_when_driver_rejects_vsync(app, monkeypatch):
    orig = pygame.display.set_mode
    calls = []

    def flaky_set_mode(size, flags=0, *args, **kwargs):
        calls.append(kwargs.get("vsync"))
        if kwargs.get("vsync") == 1:
            raise pygame.error("vsync unsupported")
        return orig(size, flags)

    monkeypatch.setattr(pygame.display, "set_mode", flaky_set_mode)
    app.settings.set("vsync", True)
    assert app.apply_display_settings() is True
    assert calls == [1, None]


def test_hw_accel_scaled_renderer_and_fallback(app, monkeypatch):
    import os
    from game.core.config import CANVAS_W, CANVAS_H

    # На dummy-драйвере аппаратный вывод автоматически не активируется:
    assert app.settings.get("hw_accel") is True
    assert app._use_scaled_renderer() is False

    # Имитируем реальный GPU-драйвер, поддерживающий pygame.SCALED:
    monkeypatch.setattr(app, "headless", False)
    monkeypatch.setattr(pygame.display, "get_driver", lambda: "windows")
    calls = []
    resized = []

    class FakeScaledSurface:
        def __init__(self, size, flags):
            self._size = tuple(size)
            self._flags = int(flags)
        def get_size(self):
            return self._size
        def get_flags(self):
            return self._flags
        def blit(self, src, pos):
            pass

    def fake_set_mode(size, flags=0, *args, **kwargs):
        calls.append((tuple(size), flags, kwargs.get("vsync"), os.environ.get("SDL_RENDER_SCALE_QUALITY")))
        return FakeScaledSurface(size, flags)

    monkeypatch.setattr(pygame.display, "set_mode", fake_set_mode)
    monkeypatch.setattr(app, "_resize_sdl_window", lambda size, center=False: resized.append((tuple(size), center)))
    app.settings.data.update(display_mode="windowed", resolution_auto=False, resolution=[1920, 1080], smooth_scaling=True)
    assert app.apply_display_settings() is True
    assert app._scaled_active is True
    assert calls[-1] == ((CANVAS_W, CANVAS_H), pygame.RESIZABLE | pygame.SCALED, 0, "1")
    assert resized[-1] == ((1920, 1080), True)
    assert app._applied_size == (1920, 1080)

    # Переключение сглаживания пересоздаёт текстуру с nearest ("0"):
    scene = app.open_section("settings")
    next(b for b in scene.tab_buttons if b.id == "set_tab_3").callback()
    next(b for b in scene.body_buttons if b.id == "graphics_smooth_scaling").callback()
    assert app.settings.get("smooth_scaling") is False
    assert calls[-1][3] == "0"

    # Если драйвер «срезает» флаг SCALED — авто-fallback на классический set_mode(size, flags):
    calls.clear()
    monkeypatch.setattr(pygame.display, "set_mode", lambda size, flags=0, *a, **kw: (
        calls.append((tuple(size), flags)) or FakeScaledSurface(size, flags & ~pygame.SCALED)
    ))
    assert app.apply_display_settings() is True
    assert app._scaled_active is False
    assert calls == [((CANVAS_W, CANVAS_H), pygame.RESIZABLE | pygame.SCALED), ((1920, 1080), pygame.RESIZABLE)]

    # Выключение hw_accel в настройках сразу переходит на CPU-режим:
    calls.clear()
    next(b for b in scene.body_buttons if b.id == "graphics_hw_accel").callback()
    assert app.settings.get("hw_accel") is False
    assert app._scaled_active is False
    assert calls == [((1920, 1080), pygame.RESIZABLE)]

    # Восстанавливаем настоящую поверхность окна для последующих тестов фикстуры:
    monkeypatch.undo()
    app.apply_display_settings()


def test_run_loop_uses_selected_fps_cap(app):
    observed = []

    class ClockStub:
        def tick(self, cap):
            observed.append(cap)
            return 16

        @staticmethod
        def get_fps():
            return 60.0

    app.settings.set("fps_limit", 120)
    app.clock = ClockStub()
    app.handle_window_events = lambda: setattr(app.input, "quit_requested", True)
    app._run_loop(1.0 / 60.0)
    assert observed == [120]


def test_anya_rush_warns_then_charges_and_is_anya_only(app):
    assert CODEX_MAP["anya_rush"]["mode"] == MODE_ANYA
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.companion_pos.update(0.0, 0.0)
    b.player_pos.update(320.0, 0.0)
    b.player_hp = b.max_player_hp
    b.invuln_timer = 0.0

    assert b.trigger_attack("anya_rush")
    assert b.anya_rush["phase"] == "windup"
    start_x = b.companion_pos.x
    b._update_companion(0.40)
    assert b.companion_pos.x == pytest.approx(start_x), "Аня должна дать время свернуть с линии"
    b._update_companion(0.43)
    assert b.anya_rush["phase"] == "dash"
    b._update_companion(0.32)
    assert b.companion_pos.x > start_x
    assert b.player_hp < b.max_player_hp, "рывок должен задевать игрока на своей траектории"

    fam = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert not fam.trigger_attack("anya_rush")


def test_anya_zone_control_has_clear_warning_safe_gap_and_single_hit(app):
    assert CODEX_MAP["anya_zone_control"]["mode"] == MODE_ANYA
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.companion_pos.update(0.0, -300.0)
    b.player_pos.update(0.0, 0.0)
    b.player_hp = b.max_player_hp
    b.invuln_timer = 0.0

    assert b.trigger_attack("anya_zone_control")
    zone = next(h for h in b.hazards if h.get("kind") == "anya_zone_control")
    assert zone["warn_dur"] == 1.05 and zone["active_dur"] == 0.72
    assert len(b._anya_zone_segments(zone)) == 3

    # Центр закрытой линии бьёт один раз, а не тикает каждый кадр.
    zone["t"] = zone["warn_dur"] - 0.02
    hp0 = b.player_hp
    b._update_hazards(0.03)
    assert zone["activated"] and zone["hit"]
    assert b.player_hp < hp0
    hp1 = b.player_hp
    b._update_hazards(0.05)
    assert b.player_hp == hp1

    # Между соседними линиями оставлен проход, который действительно безопасен.
    b2 = app.start_battle(MODE_ANYA, skip_intro=True)
    b2.companion_pos.update(0.0, -300.0)
    b2.player_pos.update(0.0, 0.0)
    b2.player_hp = b2.max_player_hp
    b2.invuln_timer = 0.0
    assert b2.trigger_attack("anya_zone_control")
    gap = next(h for h in b2.hazards if h.get("kind") == "anya_zone_control")
    b2.player_pos.update(75.0, 0.0)
    gap["t"] = gap["warn_dur"] - 0.02
    hp_gap = b2.player_hp
    b2._update_hazards(0.03)
    assert b2.player_hp == hp_gap

    fam = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert not fam.trigger_attack("anya_zone_control")


def test_codex_discoveries_migrate_replaced_anya_attacks(tmp_path):
    path = tmp_path / "profile.json"
    path.write_text(json.dumps({
        "discovered_attacks": ["anya_bee_swarm", "anya_carrot_mines", "anya_rush"],
    }), encoding="utf-8")
    profile = ProfileData(path=path)
    assert profile.data["discovered_attacks"] == ["anya_rush", "anya_zone_control"]
