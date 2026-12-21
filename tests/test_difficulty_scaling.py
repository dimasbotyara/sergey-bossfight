# -*- coding: utf-8 -*-
"""Проверки реальных множителей сложности и текста модального выбора."""
from __future__ import annotations

import pytest

from game.core.config import (
    BOSS_MAX_HP,
    DIFFICULTIES,
    DIFFICULTY_DESCRIPTIONS,
    MODE_ANYA,
)
from game.ui.difficulty import DifficultyOverlay
from tests.helpers import capture_rendered_texts


def test_difficulties_scale_incoming_damage_and_enemy_projectile_speed(app):
    battle = app.start_battle(MODE_ANYA, skip_intro=True)
    multipliers = {
        "story": (0.55, 0.72),
        "easy": (0.78, 0.88),
        "normal": (1.00, 1.00),
        "hard": (1.22, 1.18),
        "nightmare": (1.50, 1.32),
    }

    for difficulty in DIFFICULTIES:
        damage_mult, speed_mult = multipliers[difficulty]
        app.settings.set("difficulty", difficulty, save=False)
        battle.player_hp = battle.max_player_hp
        battle.invuln_timer = 0.0
        before = battle.player_hp
        assert battle._hurt_player(10.0, source="difficulty_test")
        assert before - battle.player_hp == pytest.approx(10.0 * damage_mult)

        battle.projectiles.clear()
        projectile = battle._spawn_enemy_proj("orb", 0.0, 0.0, 100.0, 0.0)
        assert projectile["vx"] == pytest.approx(100.0 * speed_mult)
        assert battle.boss_max_hp == BOSS_MAX_HP


def test_difficulty_picker_displays_all_current_effects(app):
    overlay = DifficultyOverlay(app)
    with capture_rendered_texts() as rendered:
        overlay.draw(app.canvas)

    assert len(overlay.buttons) == len(DIFFICULTIES) + 1
    assert all(DIFFICULTY_DESCRIPTIONS[key] for key in DIFFICULTIES)
    joined = " ".join(rendered)
    for multiplier in ("×0,55", "×0,72", "×0,78", "×0,88", "×1,00", "×1,22", "×1,18", "×1,50", "×1,32"):
        assert multiplier in joined
    assert "4800 HP" in joined
    assert "темп атак одинаков" in joined
