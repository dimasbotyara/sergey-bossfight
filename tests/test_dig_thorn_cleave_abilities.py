# -*- coding: utf-8 -*-
"""Новые способности магазина: «Подкоп Навального», «Щит-колючка», «Разрез маной».

Проверяем поведение в бою:
- «Подкоп Навального» (база `dig`, бесплатный подарок витрины, клавиша слота
  или отдельная привязка «Подкоп» = G): 20 маны, откат 50 с, 1.5 с корня → яма
  до 15 с; в яме −80% входящего урона, +3 HP/с, −2 маны/с (пассивный реген маны
  молчит), урон «сквозь Сергея» через `pass_dps`, выход по нулю маны/времени/
  повторному нажатию, форма фембоя слетает.
- «Щит-колючка» (редкая, 9 000): щит ловит снаряд, сам съедает его урон, а
  снаряд летит обратно в Сергея с уроном ÷3 (целочисленно, минимум 1).
- «Разрез маной» (редкая, 11 000): дуга-вариант — снаряды НЕ отражает, бьёт
  Сергея на ⅘ урона мана-выстрела (18 → 14.4) за 2.5 маны, эпичная анимация.
- Никаких самодельных «второго дыхания / вампиризма / последнего шанса» в
  каталоге нет: пассивки прежние (10 улучшений).
"""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import BOSS_RADIUS, MODE_ANYA, PLAYER_RADIUS
from game.data.loadout import (STARTER_FORCE_OFFER_ID, derive_stats,
                               loadout_state, sanitize_loadout_state)


def _give(app, *ids):
    st = loadout_state(app.profile)
    for iid in ids:
        from game.data.loadout import item_by_id
        it = item_by_id(iid)
        key = "owned_abilities" if it["kind"] == "ability" else "owned_upgrades"
        if iid not in st[key]:
            st[key].append(iid)
    return st


def _dig_battle(app):
    st = _give(app, STARTER_FORCE_OFFER_ID)
    st["ability_slots"][0] = STARTER_FORCE_OFFER_ID
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.cheat_god = False
    b.invuln_timer = 0.0
    b.parry_timer = 0.0
    b.player_hp = 100.0
    b.player_mana = 100.0
    b.boss_hp = b.boss_max_hp = 100000.0
    return b


# ---------------------------------------------------------------------------
# Подкоп
# ---------------------------------------------------------------------------

def test_dig_costs_mana_and_starts_root_then_pit(app):
    b = _dig_battle(app)
    assert b._slot_base(0) == "dig"
    assert b.do_dig() is True
    assert b.player_mana == pytest.approx(80.0)       # 20 маны вперёд
    assert b.dig_cd == pytest.approx(50.0)
    assert b._dig_rooted() and b.dig_timer == 0.0     # сначала 1.5 с корня
    # Пока зарываемся — повторный do_dig не запускается.
    assert b.do_dig() is False

    # Через 1.5 с корень заканчивается и открывается яма на 15 с.
    b._update_dig(1.5)
    assert not b._dig_rooted()
    assert b.dig_timer == pytest.approx(15.0)
    assert b._dig_busy()

    # Яма кончается по таймеру — вылезаем.
    b._update_dig(15.0)
    assert b.dig_timer == 0.0 and not b._dig_busy()


def test_dig_requires_mana(app):
    b = _dig_battle(app)
    b.player_mana = 5.0
    assert b.do_dig() is False
    assert b.player_mana == 5.0
    assert not b._dig_busy() and b.dig_cd == 0.0


def test_dig_pit_heals_drains_mana_and_blocks_passive_regen(app):
    b = _dig_battle(app)
    b.player_hp = 50.0
    assert b.do_dig()
    b._update_dig(1.5)            # вошли в яму (вне _update_player, поэтому без регена)
    mana_at_entry = b.player_mana
    hp_at_entry = b.player_hp

    # Кадр _update_player в яме: пассивного регена нет, зато +3 HP/с и −2 маны/с.
    b._update_player(1.0 / 60.0, app.input)
    assert b.player_mana < mana_at_entry            # только слив, без +3/с
    assert b.player_mana == pytest.approx(mana_at_entry - 2.0 / 60.0, abs=0.02)

    # Секунда в яме: +3 HP и −2 маны.
    mana_before, hp_before = b.player_mana, b.player_hp
    b._update_player(1.0, app.input)
    assert b.player_mana == pytest.approx(mana_before - 2.0, abs=0.05)
    assert b.player_hp == pytest.approx(hp_before + 3.0, abs=1.01)
    assert b.player_hp > hp_at_entry


def test_dig_pit_reduces_incoming_damage_by_80_percent(app):
    b = _dig_battle(app)
    assert b.do_dig()
    b._update_dig(1.5)
    b.player_hp = 100.0
    b.dig_timer = 10.0
    b.invuln_timer = 0.0
    b.shield_timer = b.shield_hp = 0.0
    b._hurt_player(50.0, source="test_dig_dr")
    dr_dmg = 100.0 - b.player_hp

    # Тот же удар без ямы — для сравнения берём формулу напрямую.
    b2 = _dig_battle(app)
    b2.player_hp = 100.0
    b2.invuln_timer = 0.0
    b2.shield_timer = b2.shield_hp = 0.0
    b2._hurt_player(50.0, source="test_dig_dr")
    plain_dmg = 100.0 - b2.player_hp

    assert dr_dmg == pytest.approx(plain_dmg * 0.2, rel=0.02)


def test_dig_deals_pass_damage_through_sergey(app):
    b = _dig_battle(app)
    b.player_pos.update(b.boss_pos.x, b.boss_pos.y)
    assert b.do_dig()
    b._update_dig(1.5)
    hp0 = b.boss_hp
    b._update_dig(1.0)
    dealt = hp0 - b.boss_hp
    assert dealt == pytest.approx(20.0, abs=2.0)

    # Вдали от Сергея урон «сквозь» не идёт.
    b.player_pos.update(600.0, 600.0)
    hp1 = b.boss_hp
    b._update_dig(1.0)
    assert b.boss_hp == pytest.approx(hp1)


def test_dig_ends_when_mana_runs_out(app):
    b = _dig_battle(app)
    b.player_mana = 30.0
    assert b.do_dig()                      # 30 → 10
    b._update_dig(1.5)
    assert b.dig_timer == pytest.approx(15.0)
    b.player_mana = 0.5
    b._update_dig(1.0)                     # слив до нуля → вылезаем
    assert b.dig_timer == 0.0 and not b._dig_busy()


def test_dig_cancels_femboy_and_repeat_key_ends_it(app):
    b = _dig_battle(app)
    b.femboy_timer = 10.0
    b.shield_timer = 3.0
    b.shield_hp = 45.0
    assert b.do_dig()
    assert b.femboy_timer == 0.0 and b.shield_timer == 0.0
    b._update_dig(1.5)

    # Повторное нажатие клавиши слота с подкопом — вылезти раньше срока.
    app.input.pressed_scancodes.add(pygame.KSCAN_SPACE)
    b._update_player(1.0 / 60.0, app.input)
    app.input.pressed_scancodes.discard(pygame.KSCAN_SPACE)
    assert b.dig_timer == 0.0 and not b._dig_busy()


def test_dig_state_resets_on_respawn(app):
    b = _dig_battle(app)
    assert b.do_dig()
    b._update_dig(1.5)
    assert b._dig_busy()
    b._respawn_fight_state()
    assert b.dig_timer == 0.0 and b._dig_enter_t == 0.0
    assert b.dig_cd == 0.0 and not b._dig_busy()


def test_dig_draws_pit_and_mound_without_error(app):
    b = _dig_battle(app)
    surf = pygame.Surface((1280, 720))
    assert b.do_dig()
    b.camera.center.update(b.player_pos.x, b.player_pos.y)
    b.camera.setup_surface(surf)
    b._draw_dig_mound(surf)               # корень — земляной вал
    b._update_dig(1.5)
    b._draw_dig_pit(surf)                 # в яме — тёмная дыра
    b._draw_world(surf)                   # и весь мир рисуется без падений
    assert b._last_player_rect is not None


# ---------------------------------------------------------------------------
# Щит-колючка
# ---------------------------------------------------------------------------

def _thorn_battle(app):
    st = _give(app, "thorn_shield")
    st["ability_slots"][3] = "thorn_shield"
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.cheat_god = False
    b.invuln_timer = 0.0
    b.parry_timer = 0.0
    b.player_hp = 140.0
    b.player_mana = 100.0
    b.boss_hp = b.boss_max_hp = 100000.0
    assert b.do_shield()
    return b


def _enemy_proj(b, x, y, dmg=18.0):
    return {"kind": "orb", "from_player": False, "reflected": False, "age": 1.0,
            "x": x, "y": y, "vx": 0.0, "vy": 0.0, "r": 12.0, "dmg": dmg,
            "life": 3.0, "spin": 0.0}


def test_thorn_shield_reflects_at_one_third_damage(app):
    b = _thorn_battle(app)
    b.companion_pos.update(900.0, 900.0)
    shield_before = b.shield_hp
    p = _enemy_proj(b, b.player_pos.x, b.player_pos.y - 28.0, dmg=18.0)
    b.projectiles = [p]
    b._update_projectiles(1.0 / 60.0)

    # Снаряд отражён: летит от игрока, помечен как игроковский.
    assert p["from_player"] is True and p["reflected"] is True
    # Урон: (18 * 2.4) / 3 = 14.4 → целое вниз = 14.
    assert p["dmg"] == pytest.approx(14.0)
    # Щит, как и всегда, съел урон исходного снаряда.
    assert b.shield_hp < shield_before
    assert b.player_hp == 140.0
    assert b.reflect_count >= 1


def test_thorn_reflected_damage_is_at_least_one(app):
    b = _thorn_battle(app)
    p = _enemy_proj(b, b.player_pos.x, b.player_pos.y - 28.0, dmg=0.1)
    b.projectiles = [p]
    b._update_projectiles(1.0 / 60.0)
    assert p["from_player"] is True
    assert p["dmg"] == pytest.approx(1.0)


def test_plain_shield_does_not_reflect(app):
    """Обычный «Пузырь-щит» (без колючки) снаряды по-прежнему просто глотает."""
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 0.0
    b.player_hp = 140.0
    b.player_mana = 100.0
    assert b.do_shield()
    p = _enemy_proj(b, b.player_pos.x, b.player_pos.y - 28.0, dmg=18.0)
    b.projectiles = [p]
    b._update_projectiles(1.0 / 60.0)
    assert not p.get("reflected")
    assert b.reflect_count == 0


# ---------------------------------------------------------------------------
# Разрез маной (cleave)
# ---------------------------------------------------------------------------

def _cleave_battle(app):
    st = _give(app, "mana_cleave")
    st["ability_slots"][1] = "mana_cleave"
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 0.0
    b.player_hp = 140.0
    b.player_mana = 100.0
    b.boss_hp = b.boss_max_hp = 100000.0
    b.companion_pos.update(900.0, 900.0)
    b.slash_cd = 0.0
    b.player_pos.update(0.0, 0.0)
    b.boss_pos.update(0.0, -110.0)       # Сергей прямо по курсу
    app.input.mouse_pos = (640, 100)     # курсор — вверх от игрока
    return b


def test_cleave_hits_boss_for_80_percent_of_mana_shot(app):
    b = _cleave_battle(app)
    assert b._ability_params("slash")["cleave"] is True
    mana0 = b.player_mana
    hp0 = b.boss_hp
    assert b.do_slash() is True
    assert b.player_mana == pytest.approx(mana0 - 2.5)
    assert hp0 - b.boss_hp == pytest.approx(18.0 * 0.8, rel=0.01)


def test_cleave_does_not_reflect_projectiles(app):
    b = _cleave_battle(app)
    p = _enemy_proj(b, b.player_pos.x, b.player_pos.y - 90.0, dmg=18.0)
    b.projectiles = [p]
    assert b.do_slash() is True
    assert not p.get("reflected")
    assert p["from_player"] is False
    assert b.reflect_count == 0
    # …и при этом Сергей всё равно получил урон.
    assert b.boss_hp < b.boss_max_hp


def test_cleave_has_epic_swing_animation(app):
    b = _cleave_battle(app)
    b.fx.rings.clear()
    assert b.do_slash() is True
    # Эпичный замах — три дуги вместо одной + ударная волна.
    arcs = [r for r in b.fx.rings if "reach" in r]
    assert len(arcs) >= 3
    assert any(getattr(w, "max_radius", 0) > 40 for w in b.fx.waves)


def test_cleave_needs_mana(app):
    b = _cleave_battle(app)
    b.player_mana = 1.0
    assert b.do_slash() is False
    assert b.player_mana == 1.0 and b.slash_cd == 0.0


def test_cleave_in_femboy_still_uses_cleave_damage(app):
    """Форма фембоя не превращает разрез обратно в обычную дугу."""
    b = _cleave_battle(app)
    b.femboy_timer = 10.0
    b.slash_cd = 0.0
    hp0 = b.boss_hp
    assert b.do_slash() is True
    assert hp0 - b.boss_hp == pytest.approx(18.0 * 0.8, rel=0.01)


def test_dig_binding_triggers_equipped_dig_and_requires_equip(app):
    """Клавиша «Подкоп» (G) работает, если подкоп надет, и молчит, если нет."""
    from game.core.input_state import make_default_bindings
    assert "dig" in make_default_bindings()

    # Не надет — клавиша ничего не делает.
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.player_mana = 100.0
    app.input.pressed_scancodes.add(pygame.KSCAN_G)
    b._update_player(1.0 / 60.0, app.input)
    app.input.pressed_scancodes.discard(pygame.KSCAN_G)
    assert not b._dig_busy() and b.player_mana == pytest.approx(100.0)

    # Надет — та же клавиша запускает подкоп.
    b2 = _dig_battle(app)
    b2.player_mana = 100.0
    app.input.pressed_scancodes.add(pygame.KSCAN_G)
    b2._update_player(1.0 / 60.0, app.input)
    app.input.pressed_scancodes.discard(pygame.KSCAN_G)
    assert b2._dig_busy()
    assert b2.player_mana < 100.0


def test_no_invented_passives_in_catalog(app):
    """В каталоге нет самопридуманных «второго дыхания / вампиризма»."""
    from game.data.loadout import UPGRADES
    ids = {u["id"] for u in UPGRADES}
    assert not ({"second_wind", "last_stand", "vampire_fang"} & ids)
    stats = derive_stats(sanitize_loadout_state(None))
    for flag in ("second_wind", "last_stand", "vampire_fang", "lifesteal_pct"):
        assert flag not in stats
