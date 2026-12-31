# -*- coding: utf-8 -*-
"""Новые способности и пассивки 2026 (см. `docs/NEW_ABILITIES.md`).

Быстрые проверки поведения в бою (без рендера):
- Двойной рывок: два заряда с независимым откатом 2.2 с.
- Рывок-торнадо: отталкивает босса и отбрасывает ближайшие снаряды.
- Сквозь лазеры: урон лучей игнорируется, пока идёт рывок.
- Дуга-веер 360° / Вампирская дуга.
- Щит-батарея / Щит-пиявка / Лечение от щита.
- Блинк-возврат / Блинк-зарядка / Тайный блинк.
- Секундная пауза / Машина времени.
- Пассивки: крепкая башка, толстая кожа, последний рубеж, предсмертный рывок,
  вампирский клык, мана-вампир, критическая мана, нетрезвый расчёт, адреналин.
"""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import MODE_ANYA
from game.data.loadout import derive_stats, item_by_id, loadout_state


def _give(app, *ids):
    st = loadout_state(app.profile)
    for iid in ids:
        it = item_by_id(iid)
        key = "owned_abilities" if it["kind"] == "ability" else "owned_upgrades"
        if iid not in st[key]:
            st[key].append(iid)
    # Абсолютные пути не нужны: слоты ставим в тесте через app.
    return st


def _battle(app, abilities=(), upgrades=(), slots=None, mode=MODE_ANYA):
    st = _give(app, *abilities, *upgrades)
    for i, iid in enumerate(upgrades):
        st["upgrade_slots"][i % len(st["upgrade_slots"])] = iid
    if slots:
        for idx, iid in slots.items():
            st["ability_slots"][idx] = iid
    b = app.start_battle(mode, skip_intro=True)
    b.cheat_god = False
    b.invuln_timer = 0.0
    b.parry_timer = 0.0
    b.player_hp = 100.0
    b.player_mana = 100.0
    b.boss_hp = b.boss_max_hp = 100000.0
    b.player_drunk = 0.0
    return b


# ---------------------------------------------------------------------------
# Каталог и параметры
# ---------------------------------------------------------------------------

def _icon_tiles() -> dict:
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "assets/kenney_1-bit-pack/tile_definitions.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    return {int(k): v for k, v in data["tiles"].items()}


def test_new_items_have_kenney_icons_and_prices():
    from game.data.loadout import ABILITIES, UPGRADES
    tiles = _icon_tiles()
    for it in (*ABILITIES, *UPGRADES):
        assert it["icon"] in tiles, it["id"]
        assert tiles[it["icon"]]["type"] == "icon", it["id"]
        assert tiles[it["icon"]]["name"], it["id"]
        assert it["price"] >= 0
    assert item_by_id("time_machine")["rarity"] == "legendary"
    assert item_by_id("time_machine")["price"] == 60000
    assert item_by_id("last_line")["price"] == 8500
    assert item_by_id("death_dash")["price"] == 28000


def _stats_with(*ids):
    from game.data.loadout import derive_stats, sanitize_loadout_state
    st = sanitize_loadout_state(None)
    st["owned_upgrades"].extend(ids)
    for i, iid in enumerate(ids):
        st["upgrade_slots"][i % len(st["upgrade_slots"])] = iid
    return derive_stats(st)


def test_derive_stats_exposes_new_passives():
    s = _stats_with("thick_skull", "thick_skin", "mana_accumulator", "last_line", "death_dash")
    assert s["max_hp_bonus"] == 30
    assert s["max_mana_bonus"] == 30
    assert s["damage_taken_mult"] == pytest.approx(0.9)
    assert s["low_hp_dr"] == pytest.approx(0.3)
    assert s["last_stand"] is True and s["last_stand_dmg_mult"] == pytest.approx(2.0)
    s = _stats_with("shield_healing", "vampiric_fang", "mana_vampire", "critical_mana", "turbo_boots")
    assert s["shield_heal_per_sec"] == pytest.approx(2.0)
    assert s["boss_dmg_heal_pct"] == pytest.approx(0.005)
    assert s["mana_on_hit"] == pytest.approx(0.6)
    assert s["crit_chance"] == pytest.approx(0.10)
    assert s["crit_mult"] == pytest.approx(1.5)
    assert s["move_speed_mult"] == pytest.approx(1.10)
    s = _stats_with("mana_turbine", "adrenaline", "drunk_calculation")
    assert s["mana_regen_mult"] == pytest.approx(1.5)
    assert s["adrenaline"] is True
    assert s["drunk_dmg_mult"] == pytest.approx(1.2)


# ---------------------------------------------------------------------------
# Блок 1 — варианты существующих способностей
# ---------------------------------------------------------------------------

def test_double_dash_has_two_charges(app):
    b = _battle(app, ["double_dash"], slots={0: "double_dash"})
    assert b._slot_base(0) == "dash"
    assert b.do_dash() is True
    assert b.do_dash() is True          # второй заряд сразу
    assert b.do_dash() is False         # заряды кончились
    b._tick_dash_charges(2.3)
    assert b.do_dash() is True


def test_tornado_dash_pushes_boss_and_deflects(app):
    b = _battle(app, ["tornado_dash"], slots={0: "tornado_dash"})
    b.player_pos.update(b.boss_pos.x + 120.0, b.boss_pos.y)
    dist_before = b.player_pos.distance_to(b.boss_pos)
    pr = b._spawn_enemy_proj("orb", b.player_pos.x, b.player_pos.y - 28.0, 0.0, 0.0,
                             r=9.0, dmg=10.0, life=3.0)
    pr["age"] = 0.5
    assert b.do_dash() is True
    assert b.player_pos.distance_to(b.boss_pos) > dist_before   # босса оттолкнуло
    assert pr.get("from_player") is True or pr not in b.projectiles


def test_laser_dash_ignores_beam_damage(app):
    b = _battle(app, ["laser_dash"], slots={0: "laser_dash"})
    b.player_pos.update(0.0, 0.0)
    hp = b.player_hp
    b.do_dash()
    assert b.dash_timer > 0.0
    b._damage_player_with_beams([(0.0, 0.0)], [0.0], 0.4, 200.0, 0.25)
    assert b.player_hp == pytest.approx(hp)


def test_fan_slash_reflects_from_all_sides(app):
    b = _battle(app, ["fan_slash"], slots={1: "fan_slash"})
    assert b._slot_base(1) == "slash"
    b.player_pos.update(0.0, 0.0)
    behind = b._spawn_enemy_proj("orb", 0.0, 90.0, 0.0, -200.0, r=9.0, dmg=10.0, life=3.0)
    behind["age"] = 0.5
    assert b.do_slash() is True
    assert behind.get("from_player") is True or behind not in b.projectiles


def test_vampire_slash_heals_every_second_reflect(app):
    b = _battle(app, ["vampire_slash"], slots={1: "vampire_slash"})
    b.player_hp = 50.0
    for i in range(2):
        pr = b._spawn_enemy_proj("orb", 0.0, 40.0 + i, 0.0, 0.0, r=9.0, dmg=10.0, life=3.0)
        pr["age"] = 0.5
    b.do_slash()
    assert b.player_hp > 50.0


def test_battery_shield_weaker_bubble_but_faster_mana(app):
    b = _battle(app, ["battery_shield"], slots={3: "battery_shield"})
    assert b.do_shield() is True
    assert b.shield_hp <= 30.0
    assert b._ability_params("shield").get("battery") is True


def test_leech_shield_returns_hp_and_shield_healing(app):
    b = _battle(app, ["leech_shield", "shield_healing"], slots={3: "leech_shield"})
    b.player_hp = 40.0
    b.do_shield()
    b.shield_hp = 5.0
    b._hurt_player(5.0)
    # 20% поглощённого урона вернулось в HP
    assert b.player_hp > 40.0


def test_return_blink_teleports_back(app):
    b = _battle(app, ["return_blink"], slots={4: "return_blink"})
    b.player_pos.update(0.0, 0.0)
    start = pygame.Vector2(b.player_pos)
    assert b.try_blink(0.0) is True
    b._do_blink_return()
    assert b.player_pos.distance_to(start) < 3.0


def test_charge_blink_reaches_further_when_held(app):
    b = _battle(app, ["charge_blink"], slots={4: "charge_blink"})
    short, _ = b._blink_charge_params(0.0)
    far, cost_far = b._blink_charge_params(1.2)
    assert far > short and far <= 381.0 and cost_far <= 12.0


def test_secret_blink_is_free_and_restores_mana(app):
    b = _battle(app, ["secret_blink"], slots={4: "secret_blink"})
    b.player_mana = 0.0
    assert b.try_blink(0.0) is True
    assert b.player_mana > 0.0


# ---------------------------------------------------------------------------
# Блок 2 — Секундная пауза и Машина времени (через те же 5 слотов)
# ---------------------------------------------------------------------------

def test_time_stop_slows_enemy_projectiles(app):
    b = _battle(app, ["time_stop"], slots={2: "time_stop"})
    normal = b._spawn_enemy_proj("orb", 400.0, 0.0, 200.0, 0.0, r=9.0, dmg=10.0, life=5.0)
    assert b.do_time_stop() is True
    slowed = b._spawn_enemy_proj("orb", 400.0, 200.0, 200.0, 0.0, r=9.0, dmg=10.0, life=5.0)
    # Снаряд, выпущенный до паузы, тоже замедляется: сравниваем пройденный путь.
    x0 = slowed["x"]
    b._update_projectiles(0.1)
    step_slowed = slowed["x"] - x0
    b._time_stop_timer = 0.0
    x1 = normal["x"]
    b._update_projectiles(0.1)
    step_normal = normal["x"] - x1
    assert step_slowed == pytest.approx(step_normal * 0.25, rel=0.05)


def test_time_machine_rewinds_hp_and_position(app):
    b = _battle(app, ["time_machine"], slots={2: "time_machine"})
    assert b._slot_base(2) == "time_machine"
    start = pygame.Vector2(b.player_pos)
    b.battle_time = 10.0
    b._time_snapshots = [(10.0 - 1.5, pygame.Vector2(start), 100.0)]
    b.player_hp = 20.0
    b.player_pos.update(start.x + 200.0, start.y)
    assert b.do_time_machine() is True
    assert b.player_hp == pytest.approx(100.0)
    assert b.player_pos.distance_to(start) < 3.0


# ---------------------------------------------------------------------------
# Блок 3 — пассивки в бою
# ---------------------------------------------------------------------------

def test_last_stand_saves_from_lethal_hit(app):
    b = _battle(app, [], ["death_dash"])
    b.player_hp = 5.0
    b._hurt_player(999.0)
    assert b.player_hp > 0.0
    assert b._last_stand_timer > 0.0
    assert b.invuln_timer > 0.0


def test_low_hp_damage_reduction(app):
    plain = _battle(app)
    plain.player_hp = 20.0
    plain._hurt_player(10.0)
    dmg_plain = 20.0 - plain.player_hp
    b = _battle(app, [], ["last_line"])
    b.player_hp = 20.0
    b._hurt_player(10.0)
    dmg_reduced = 20.0 - b.player_hp
    assert dmg_plain > 0.0
    assert dmg_reduced == pytest.approx(dmg_plain * 0.7, rel=0.02)


def test_crit_mana_can_crit_for_red_number(app):
    b = _battle(app, [], ["critical_mana"])
    total = sum(b.damage_boss(10.0) for _ in range(40))
    assert total > 400.0     # часть ударов кританула ×1.5


def test_fang_and_mana_vampire(app):
    b = _battle(app, [], ["vampiric_fang", "mana_vampire"])
    b.player_hp = 50.0
    b.player_mana = 10.0
    b.damage_boss(100.0)
    assert b.player_hp > 50.0
    assert b.player_mana > 10.0


def test_drunk_calculation_boosts_damage(app):
    from game.core.config import MODE_FAMSUL
    b = _battle(app, [], ["drunk_calculation"], mode=MODE_FAMSUL)
    b.player_drunk = 50.0      # трезвость 50% < 75%
    dmg = b.damage_boss(10.0)
    assert dmg == pytest.approx(12.0, rel=0.02)
