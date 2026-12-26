# -*- coding: utf-8 -*-
"""Регресс-тесты: плавные анимации оверлеев/паузы/переходов, ачивка яда, двойной Влад и свечение зелий."""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA
from game.data.achievements import ACHIEVEMENT_MAP
from game.ui.audio_setup import AudioSetupOverlay
from game.ui.difficulty import DifficultyOverlay
from game.ui.resolution import ResolutionOverlay


def _pickup_now(battle, kind: str) -> None:
    battle.pickups.append({"kind": kind, "x": battle.player_pos.x, "y": battle.player_pos.y, "t": 0.0})
    battle._update_pickups(0.0)


def test_poison_pickup_grants_achievement_unless_cheated(app):
    assert "poison_pickup" in ACHIEVEMENT_MAP
    app.profile.data["achievements"] = {}
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    _pickup_now(b, "poison")
    assert app.profile.is_unlocked("poison_pickup")

    # С читами достижение не выдаётся!
    app.profile.data["achievements"] = {}
    b2 = app.start_battle(MODE_ANYA, skip_intro=True)
    b2.cheats_used = True
    app.achievements.lock_for_battle()
    _pickup_now(b2, "poison")
    assert not app.profile.is_unlocked("poison_pickup")


def test_vlad_potion_enables_dual_vlad_left_and_right_and_grants_double_scream(app):
    assert "double_scream" in ACHIEVEMENT_MAP
    assert ACHIEVEMENT_MAP["double_scream"]["title"] == "Двойной крик"
    app.profile.data["achievements"] = {}
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b._vlad_cd = 0.0
    b._vlad_extra_charges = 0

    _pickup_now(b, "vlad")
    assert b._vlad_total_charges() == 2

    # Первый Влад — слева как обычно, ачивки ещё нет.
    assert b.trigger_vlad_voice(deal_damage=True) is True
    assert b._vlad_active_t > 0.0
    assert b._vlad_right_active_t == 0.0
    assert not app.profile.is_unlocked("double_scream")

    # Второй Влад поверх первого — появляется справа и выдаёт «Двойной крик»!
    assert b.trigger_vlad_voice(deal_damage=True) is True
    assert b._vlad_active_t > 0.0
    assert b._vlad_right_active_t > 0.0
    assert b._vlad_right_blast_t > 0.0
    assert app.profile.is_unlocked("double_scream")

    # Отрисовка обоих Владов и двойных звуковых волн:
    surf = pygame.Surface((1280, 720))
    b.draw(surf)
    assert b._last_vlad_rect is not None
    assert b._last_vlad_right_rect is not None
    assert b._last_vlad_right_rect.centerx > b._last_vlad_rect.centerx


def test_modals_pause_and_scene_transitions_animate(app):
    surf = pygame.Surface((1280, 720))

    # 1) Выбор сложности
    d_ov = DifficultyOverlay(app)
    assert d_ov.open_t == 0.0
    d_ov.update(app.input, dt=0.10)
    assert d_ov.open_t > 0.0
    d_ov.draw(surf)
    d_ov.update(app.input, dt=0.50)
    d_ov.draw(surf)

    # 2) Выбор разрешения
    r_ov = ResolutionOverlay(app, [(1280, 720), (1920, 1080)], (1920, 1080), lambda _s: None)
    assert r_ov.open_t == 0.0
    r_ov.update(app.input, dt=0.10)
    assert r_ov.open_t > 0.0
    r_ov.draw(surf)
    r_ov.update(app.input, dt=0.50)
    r_ov.draw(surf)

    # 3) Настройка громкости при первом входе
    a_ov = AudioSetupOverlay(app)
    assert a_ov.open_t == 0.0
    a_ov.update(0.10, app.input)
    assert a_ov.open_t > 0.0
    a_ov.draw(surf)
    a_ov.update(0.50, app.input)
    a_ov.draw(surf)

    # 4) Предложение пройти обучение
    app._audio_setup_seen = True
    app._font_setup_seen = True
    app._blood_setup_seen = True
    app.settings.data["blood_setup_done"] = True
    app._tutorial_prompt_seen = False
    app.settings.data["tutorial_completed"] = False
    menu = app.go_main_menu()
    assert menu.tutorial_prompt is True
    assert menu.tutorial_prompt_t == 0.0
    menu.update(0.10, app.input)
    assert menu.tutorial_prompt_t > 0.0
    menu.draw(surf)
    menu.update(0.50, app.input)
    menu.draw(surf)

    # 5) Пауза в бою + 6) Переход между экранами (кросс-фейд)
    app.draw(app.canvas)
    assert app._has_drawn_frame is True
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert app._transition_t > 0.0
    assert app._transition_surf is not None
    app.draw(app.canvas)
    app.step(0.5, clear_input=True)
    assert app._transition_t == 0.0
    assert app._transition_surf is None

    b.paused = True
    b._pause_anim_t = 0.0
    b.draw(surf)
    b._pause_anim_t = 0.12
    b.draw(surf)
    b._pause_anim_t = 0.50
    b.draw(surf)


def test_player_potion_glow_and_animated_hud_icons_render(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b._poison_dmg_left = 20.0
    b._rainbow_ticks_left = 4
    b._rainbow_hp_left = 25.0
    b._rainbow_mana_left = 15.0
    b._speed_potion_timer = 6.0
    b._blink_no_cd_timer = 8.0
    surf = pygame.Surface((1280, 720))
    b.draw(surf)
    # Второй кадр проверяет кэш свечения и анимацию иконок при сдвиге времени.
    b.time += 0.35
    b.draw(surf)
    assert getattr(b, "_player_glow_cache", None)
