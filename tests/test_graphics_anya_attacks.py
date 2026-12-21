# -*- coding: utf-8 -*-
"""Проверки вкладки графики и двух эксклюзивных атак-компаньонов Ани."""
from __future__ import annotations

import json
import math

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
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
        "graphics_resolution_prev", "graphics_resolution_next",
        "graphics_fps_prev", "graphics_fps_next", "graphics_smooth_scaling", "graphics_show_fps",
    } <= ids
    scene.draw(app.canvas)

    # SDL dummy не всегда возвращает оконные флаги через Surface.get_flags(), поэтому проверяем
    # именно те флаги, с которыми App вызывает pygame.display.set_mode.
    original_set_mode = pygame.display.set_mode
    set_mode_calls = []

    def set_mode_spy(size, flags=0, *args, **kwargs):
        set_mode_calls.append((tuple(size), flags))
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

    fps_button = next(b for b in scene.body_buttons if b.id == "graphics_fps_next")
    fps_button.callback()
    assert app.settings.get("fps_limit") == 75
    assert app.settings.get("fps_limit") in FPS_OPTIONS

    resolutions = scene._available_resolutions()
    old = tuple(app.settings.get("resolution"))
    next(b for b in scene.body_buttons if b.id == "graphics_resolution_next").callback()
    assert tuple(app.settings.get("resolution")) in resolutions
    assert tuple(app.settings.get("resolution")) != old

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


def test_anya_bee_swarm_homes_slowly_and_is_anya_only(app):
    assert CODEX_MAP["anya_bee_swarm"]["mode"] == MODE_ANYA
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.trigger_attack("anya_bee_swarm")
    bees = [p for p in b.projectiles if p.get("kind") == "bee"]
    assert len(bees) == 7
    assert all(p.get("homing") == 1.25 and p["dmg"] == 8.0 for p in bees)

    # После четверти секунды пчёлы плавно доворачивают к игроку, а не мгновенно прилипают:
    bee = bees[0]
    bee.update(x=300.0, y=300.0, vx=250.0, vy=0.0, age=0.3)
    b.player_pos.update(400.0, 100.0)
    b._update_projectiles(0.1)
    assert bee["vy"] < 0.0
    assert math.hypot(bee["vx"], bee["vy"]) == pytest.approx(250.0, abs=1.0)

    fam = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert not fam.trigger_attack("anya_bee_swarm")


def test_anya_carrot_mines_have_telegraph_and_damage_once(app):
    assert CODEX_MAP["anya_carrot_mines"]["mode"] == MODE_ANYA
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.trigger_attack("anya_carrot_mines")
    mines = [h for h in b.hazards if h.get("kind") == "carrot_mine"]
    assert len(mines) == 7
    assert all(h["warn_dur"] == 0.95 and h["dmg"] == 16.0 for h in mines)

    center = mines[0]
    b.invuln_timer = 0.0
    b.player_pos.update(center["x"], center["y"])
    hp0 = b.player_hp
    center["t"] = center["warn_dur"] - 0.02
    b._update_hazards(0.03)
    assert center["exploded"]
    assert b.player_hp < hp0
    hp1 = b.player_hp
    b._update_hazards(0.05)
    assert b.player_hp == hp1, "одна морковная мина не должна повторно бить"

    fam = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert not fam.trigger_attack("anya_carrot_mines")
