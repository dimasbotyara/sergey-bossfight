# -*- coding: utf-8 -*-"""Тесты для эффекта ультрасупер-эпичного добивания Сергея (ULTRA SUPER EPIC FINISHER!)."""from __future__ import annotations

import pytest

from game.fx.finisher import DROP_TIMING, PRE_DROP_DELAY
from game.core.config import MODE_FAMSUL


def test_finisher_drop_timings():
    """Проверяем правильность таймингов дропов."""
    assert DROP_TIMING["dark_aura_funk"] == 9.975
    assert DROP_TIMING["montagem_piranha"] == 8.90


def _trigger_victory(b):
    """Запустить победу через damage_boss (как в реальных тестах)."""
    b.boss_hp = 1.0
    b.damage_boss(b.boss_hp + 500.0)


def test_finisher_state_setup_random(app):
    """Проверяем инициализацию FinisherState с случайной песней."""
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    _trigger_victory(b)
    b.app.step(1.0 / 60.0)  # пропустить кадр для обработки

    # В новом коде состояние должно стать "finisher"
    assert b.state == "finisher", f"ожидали 'finisher', получили {b.state}"

    # Убедимся, что finisher создан
    assert b.finisher is not None
    assert b.finisher.song_choice in DROP_TIMING
    assert b.finisher.drop_time == DROP_TIMING[b.finisher.song_choice]


def test_finisher_state_setup_specific_song(app):
    """Проверяем инициализацию с конкретной песней."""
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.finisher_song_choice = "dark_aura_funk"
    _trigger_victory(b)
    b.app.step(1.0 / 60.0)

    assert b.finisher is not None
    assert b.finisher.song_choice == "dark_aura_funk"
    assert b.finisher.drop_time == 9.975


def test_finisher_phase_transitions(app):
    """Проверяем переходы фаз эффекта."""
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.finisher_song_choice = "montagem_piranha"  # дроп раньше - 8.90 сек
    _trigger_victory(b)
    b.app.step(1.0 / 60.0)

    f = b.finisher
    assert f.phase == "waiting"

    # Продвигаем время до момента появления Димы (за 1 сек до дропа)
    # Фаза pre_shatter начинается когда time_to_drop <= PRE_DROP_APPEAR_DELAY (1.0 сек)
    # time_to_drop = drop_time - phase_time
    # Нам нужно phase_time = drop_time - 1.0 + 0.01 = 8.90 - 1.0 + 0.01 = 7.91
    # То есть добавить 7.91 секунд к времени
    time_to_add = f.drop_time - 1.0 + 0.01
    b.time += time_to_add
    f.update(0.1, b.time)

    assert f.phase == "pre_shatter"
    assert f.dima_visible is True


def test_finisher_player_movement(app):
    """Проверяем что игрок двигается во время эффекта."""
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    original_pos = b.player_pos.copy()
    _trigger_victory(b)
    b.app.step(1.0 / 60.0)

    f = b.finisher

    # Несколько обновлений для движения
    for _ in range(60):  # 1 секунда обновлений
        b._update_finisher(1.0 / 60.0, b.app.input)

    # Игрок должен сдвинуться
    assert b.player_pos.distance_to(original_pos) > 1.0


def test_finisher_camera_zoom(app):
    """Проверяем что камера отдаляется во время эффекта."""
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    original_zoom = b.camera.zoom_factor
    _trigger_victory(b)
    b.app.step(1.0 / 60.0)

    # Несколько обновлений для изменения зума
    for _ in range(60):  # 1 секунда обновлений
        b._update_finisher(1.0 / 60.0, b.app.input)

    # Камера должна отдалиться (zoom_factor уменьшился)
    assert b.camera.zoom_factor < original_zoom
    assert b.camera.zoom_factor > 0.0  # но не должна стать 0
