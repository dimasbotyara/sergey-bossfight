# -*- coding: utf-8 -*-
"""Регрессионные тесты обновлённого экрана смерти со статистикой попытки."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game.app import App
from game.game.battle import BattleScene
from game.game.death_timing import DISAPPOINTED_AT
from game.ui.death_screen import humanize_death_cause


def test_humanize_death_cause_maps_special_and_codex():
    assert humanize_death_cause("blackout") == "Отключачка от алкоголя"
    assert humanize_death_cause("dozer") == "Дозер"
    assert humanize_death_cause("laser_sweep") == "Двойная зачистка глазами"
    assert humanize_death_cause("") == "Ярость Сергея"


def test_death_cause_is_never_left_in_english():
    """«Смерть от: Shmup» — непонятно. Все виды снарядов и ловушек переведены."""
    for src, expected in {
        "shmup": "Шутер-веер пуль",
        "orb": "Сфера маны",
        "flag": "Барабан с флагами",
        "neuro": "Нейро-орбы короля нейронки",
        "split_orb": "Разделяшки",
        "cork": "Пробка Пандемониума",
        "head": "Головокружительный спин-шот",
        "bullet": "Снаряд Сергея",
        "bomb": "Бомба с неба",
        "fire": "Фосфорный пожар",
        "gas": "Газовая атака",
        "lemon": "Кислый лимонад",
        "rocket": "Ракетная сирена",
        "tnt": "Динамитная цепочка",
    }.items():
        assert humanize_death_cause(src) == expected, src
        # Ни одного латинского слова в подписи причины смерти.
        assert not any("a" <= ch.lower() <= "z" for ch in humanize_death_cause(src)), src


def test_death_snapshot_tracks_stats_best_progress_and_resets_on_retry():
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1920, 1080),
        )
        app.settings.set("font_id", "fira_code")
        app.settings.set("difficulty", "normal")
        b = BattleScene(app, mode="famsul")
        app.set_scene(b)
        b.battle_time = 65.0
        b.boss_max_hp = 9600.0
        b.boss_hp = 4800.0
        b.boss_phase = 2
        b.damage_taken = 140.0
        b.parry_count = 5
        b.reflect_count = 3
        b.mana_spent_total = 210.0
        app.profile.add_stat("shots_fired", 25, save=False)
        app.profile.add_stat("femboy_ults", 1, save=False)

        assert b._hurt_player(999.0, source="dozer", pierce_dodge=True) is True
        snap = b._death_snapshot
        assert snap is not None
        assert snap["difficulty_name"] == "Честный «67»"
        assert snap["pct_dealt"] == 50.0
        assert snap["damage_dealt"] == 4800.0
        assert snap["is_new_best"] is True
        assert snap["best_pct"] == 50.0
        assert snap["parry_count"] == 5
        assert snap["reflect_count"] == 3
        assert snap["shots_fired"] == 25
        assert snap["ults"] == 1
        assert snap["cause_label"] == "Дозер"
        assert snap["deaths_total"] >= 1

        # Отрисовка фазы disappointed с Fira Code на Hi-DPI не падает:
        b.death_t = DISAPPOINTED_AT + 0.8
        app.draw()
        app.present()

        # После респавна счётчики попытки сброшены:
        b._respawn_fight_state()
        assert b._death_snapshot is None
        assert b.parry_count == 0
        assert b.reflect_count == 0
        assert b.battle_time == 0.0
