# -*- coding: utf-8 -*-
"""Регрессионные тесты для `laser_sweep` (два розовых луча) и наведения `eye_lasers`."""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from game.app import App
from game.core.config import ENEMY_DAMAGE_BASE_MULT
from game.game.battle import BattleScene, MODE_ANYA


def _battle(app: App, phase: int = 1, pos=(350, 0)) -> BattleScene:
    # Тесты меряют абсолютный урон — фиксируем сложность, чтобы цифры не зависели
    # от того, какая сложность выбрана по умолчанию для новичка.
    app.settings.set("difficulty", "normal", save=False)
    b = BattleScene(app, mode=MODE_ANYA)
    b.state = "fight"
    b.boss_pos = pygame.Vector2(0, 0)
    b.boss_phase = phase
    b.player_pos = pygame.Vector2(pos)
    b.player_hp = 200.0
    b.max_hp = 200.0
    b.shield_timer = 0.0
    b.shield_hp = 0.0
    b.invuln_timer = 0.0
    b.parry_timer = 0.0
    b.perfs.clear()
    return b


def test_laser_sweep_is_phase_independent(tmp_path):
    app = App(headless=True, data_dir=tmp_path / "sergey-bossfight")
    try:
        snapshots = []
        for phase in (1, 2, 3):
            b = _battle(app, phase=phase, pos=(350, 0))
            assert b.trigger_attack("laser_sweep")
            pf = b._attack("laser_sweep")
            assert pf is not None
            snapshots.append((pf["sweep_span"], pf["dur"], pf["warn_dur"], pf["half_w"], pf["eyes_stem"]))
        assert snapshots[0] == snapshots[1] == snapshots[2]
        assert snapshots[0][0] == pytest.approx(1.55)
        assert snapshots[0][4] == "lasers2"
    finally:
        app.quit()


@pytest.mark.parametrize("phase", (1, 2, 3))
@pytest.mark.parametrize("dist", (150, 250, 350, 450, 600))
def test_laser_sweep_deals_damage_at_all_distances_and_phases(tmp_path, phase: int, dist: int):
    app = App(headless=True, data_dir=tmp_path / f"d_{phase}_{dist}")
    try:
        b = _battle(app, phase=phase, pos=(dist, 0))
        assert b.trigger_attack("laser_sweep")
        pf = b._attack("laser_sweep")
        dt = 1.0 / 60.0
        while pf in b.perfs and pf["t"] < pf["dur"]:
            b.time += dt
            b._tick_performance(dt)
            b.invuln_timer = max(0.0, b.invuln_timer - dt)
        dealt = 200.0 - b.player_hp
        # Два розовых луча: даже вдалеке каждый обязан зацепить игрока (по 13.0 * ENEMY_DAMAGE_BASE_MULT).
        expected_min = 26.0 * ENEMY_DAMAGE_BASE_MULT - 0.01
        assert dealt >= expected_min, f"laser_sweep p{phase} d={dist} нанёс только {dealt} урона"
    finally:
        app.quit()


def test_laser_sweep_honest_ticks_do_not_melt_shield_instantly(tmp_path):
    app = App(headless=True, data_dir=tmp_path / "sergey-bossfight")
    try:
        b = _battle(app, phase=1, pos=(140, -60))
        b.shield_timer = 10.0
        b.shield_hp = 45.0
        assert b.trigger_attack("laser_sweep")
        pf = b._attack("laser_sweep")
        pf["t"] = pf["warn_dur"] + 0.01
        dt = 1.0 / 60.0
        # За первые 10 кадров (~0.17 с) луч не должен выжечь весь щит: максимум 1 тик (13.0 HP).
        for _ in range(10):
            b.time += dt
            b._tick_performance(dt)
            b.invuln_timer = max(0.0, b.invuln_timer - dt)
        assert b.player_hp == 200.0
        assert b.shield_hp >= 30.0
    finally:
        app.quit()


def test_eye_lasers_tracks_from_eye_midpoint_at_long_range(tmp_path):
    app = App(headless=True, data_dir=tmp_path / "sergey-bossfight")
    try:
        for phase in (1, 2, 3):
            b = _battle(app, phase=phase, pos=(600, 0))
            assert b.trigger_attack("eye_lasers")
            pf = b._attack("eye_lasers")
            dt = 1.0 / 60.0
            while pf in b.perfs and pf["t"] < pf["dur"]:
                b.time += dt
                b._tick_performance(dt)
                b.invuln_timer = max(0.0, b.invuln_timer - dt)
            assert (200.0 - b.player_hp) > 0.0, f"eye_lasers p{phase} на 600 px ушёл мимо из-за прицела от ног"
    finally:
        app.quit()
