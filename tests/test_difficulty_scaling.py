# -*- coding: utf-8 -*-
"""Числа сложности (HP Сергея, урон, снаряды, атаки разом) и текст модального выбора."""
from __future__ import annotations

import math

import pytest

from game.core.config import DIFFICULTIES, DIFFICULTY_DESCRIPTIONS, DIFFICULTY_LABELS, MODE_ANYA, MODE_FAMSUL
from game.core.settings import DEFAULT_SETTINGS
from game.game.battle import ATTACK_GAP, VORTEX_ACTIVE, VORTEX_WARN, attacks_clash
from game.ui.difficulty import DifficultyOverlay
from tests.helpers import capture_rendered_texts, step

#            HP Сергея, урон по игроку, скорость снарядов, атак разом
EXPECTED = {
    "story": (2400, 0.40, 0.60, 1),
    "easy": (4800, 0.55, 0.72, 1),
    "normal": (9600, 1.00, 1.00, 2),
    "hard": (14400, 1.22, 1.18, 2),
    "nightmare": (21600, 1.50, 1.32, 3),
}


def _battle(app, difficulty, mode=MODE_ANYA):
    app.settings.set("difficulty", difficulty, save=False)
    return app.start_battle(mode, skip_intro=True)


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_difficulty_sets_boss_hp_damage_and_projectile_speed(app, difficulty):
    boss_hp, damage_mult, speed_mult, _ = EXPECTED[difficulty]
    battle = _battle(app, difficulty)
    assert battle.boss_hp == battle.boss_max_hp == boss_hp

    battle.invuln_timer = 0.0
    before = battle.player_hp
    assert battle._hurt_player(10.0, source="difficulty_test")
    assert before - battle.player_hp == pytest.approx(10.0 * damage_mult)

    projectile = battle._spawn_enemy_proj("orb", 0.0, 0.0, 100.0, 0.0)
    assert projectile["vx"] == pytest.approx(100.0 * speed_mult)


@pytest.mark.parametrize("mode", [MODE_ANYA, MODE_FAMSUL])
@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_sergey_keeps_that_many_compatible_attacks_running(app, difficulty, mode):
    attacks = EXPECTED[difficulty][3]
    battle = _battle(app, difficulty, mode)
    battle.cheat_god = True
    battle.boss_attack_cd = 0.0
    counts: list[int] = []
    pressure_counts: list[int] = []  # база + proximity-melee: суммарное давление на игрока
    for frame in range(60 * 20):
        battle._update_boss(1 / 60)
        running = [pf["id"] for pf in battle.perfs] + [fa["id"] for fa in battle._field_attacks]
        # Ближний удар в упор — ЗАПРОЕКТИРОВАННОЕ исключение из лимита: он идёт
        # поверх слота и может сосуществовать с несовместимой атакой (с замахом!).
        proximity = [pf for pf in battle.perfs if pf["id"] == "melee_smack" and pf.get("proximity")]
        assert len(proximity) <= 1, running
        base_running = list(running)
        for pf in proximity:
            base_running.remove(pf["id"])
        assert len(base_running) <= attacks, running
        assert not any(attacks_clash(a, b) for i, a in enumerate(base_running) for b in base_running[i + 1:]), running
        counts.append(len(base_running))
        pressure_counts.append(len(base_running) + len(proximity))
        if frame % 120 == 0:
            app.draw(app.canvas)                 # предупреждения нескольких атак рисуются вместе
        if frame % 600 == 599:                   # поле не обновляется, поэтому подметаем сами
            battle.hazards.clear()
            battle.projectiles.clear()
            battle.planes.clear()
    assert max(counts) == attacks
    # Освободилось место — новая атака начинается сразу: давление у капа почти всегда
    # (proximity-melee поверх лимита здесь тоже считается — он же идёт в бою наравне).
    assert sum(1 for c in pressure_counts if c >= attacks) > len(pressure_counts) * 0.7


def test_a_thrown_attack_holds_its_slot_until_it_lands(app):
    battle = _battle(app, "story")               # одно место под атаку
    battle.cheat_god = True
    assert battle.trigger_attack("vortex_67")    # без представления: вихрь висит на поле сам
    battle.boss_attack_cd = ATTACK_GAP
    cast: list[str] = []
    battle.trigger_attack = cast.append
    elapsed = 0.0
    while not cast and elapsed < 10.0:
        battle._update_boss(1 / 60)
        elapsed += 1 / 60
    assert elapsed == pytest.approx(VORTEX_WARN + VORTEX_ACTIVE, abs=0.05)


def test_compatible_attacks_run_together_and_a_clashing_one_replaces(app):
    battle = _battle(app, "normal")
    battle.cheat_god = True
    assert battle.trigger_attack("eye_lasers")
    assert battle.trigger_attack("bullet_ring")
    assert [pf["id"] for pf in battle.perfs] == ["eye_lasers", "bullet_ring"]
    assert battle.boss_stem == "lasers", "лучи бьют из глаз того же стикера, что на экране"

    battle._tick_performance(0.3)
    assert [pf["t"] for pf in battle.perfs] == pytest.approx([0.3, 0.3])
    assert any(p["kind"] == "orb" for p in battle.projectiles)

    assert battle.trigger_attack("charge_dash")   # таран двигает Сергея, лучи снимаются
    assert [pf["id"] for pf in battle.perfs] == ["bullet_ring", "charge_dash"]


def test_split_orb_children_take_the_speed_multiplier_once(app):
    battle = _battle(app, "story")
    parent = battle._spawn_enemy_proj("split_orb", 0.0, 0.0, 250.0, 0.0)
    parent["split_at"] = 0.0
    battle._update_projectiles(0.01)
    children = [p for p in battle.projectiles if p["kind"] == "orb"]
    assert len(children) == 3
    assert [math.hypot(p["vx"], p["vy"]) for p in children] == pytest.approx([150.0] * 3)


def test_changing_difficulty_mid_battle_keeps_the_boss_hp_share(app):
    battle = _battle(app, "normal")
    battle.boss_hp = battle.boss_max_hp * 0.25
    app.settings.set("difficulty", "nightmare", save=False)
    step(app)
    assert (battle.boss_hp, battle.boss_max_hp) == pytest.approx((5400.0, 21600.0))


def test_difficulty_picker_displays_all_current_effects(app):
    overlay = DifficultyOverlay(app)
    with capture_rendered_texts() as rendered:
        overlay.draw(app.canvas)

    assert len(overlay.buttons) == len(DIFFICULTIES) + 1
    joined = " ".join(rendered)
    for key in DIFFICULTIES:
        # Описание целиком: ничего не обрезано двумя строками под кнопкой.
        assert DIFFICULTY_DESCRIPTIONS[key] in joined
        boss_hp, damage_mult, speed_mult, attacks = EXPECTED[key]
        assert f"HP Сергея {boss_hp}" in DIFFICULTY_DESCRIPTIONS[key]
        for mult in (damage_mult, speed_mult):
            assert f"×{mult:.2f}".replace(".", ",") in DIFFICULTY_DESCRIPTIONS[key]
        assert ("по одной атаке" if attacks == 1 else f"{attacks} атаки разом") in DIFFICULTY_DESCRIPTIONS[key]


def test_newcomers_default_to_the_first_and_gentlest_difficulty():
    """Новичку по умолчанию — «Прогулка», самая первая сложность."""
    assert DEFAULT_SETTINGS["difficulty"] == DIFFICULTIES[0] == "story"
    assert DIFFICULTY_LABELS["story"] == "Прогулка"
    assert DEFAULT_SETTINGS["difficulty"] != "normal"
