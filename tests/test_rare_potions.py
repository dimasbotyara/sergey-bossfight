# -*- coding: utf-8 -*-
"""Редкие зелья из ящиков: отравление, радужное, скорость, Влада, телепортации."""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA
from game.game.battle import (
    PLAYER_SPEED,
    POISON_TOTAL_DMG,
    RARE_POTIONS,
    RAINBOW_HP_MAX,
    RAINBOW_HP_MIN,
    RAINBOW_TICK_SEC,
    RAINBOW_TICKS,
    SPEED_POTION_DURATION,
    SPEED_POTION_MULT,
    TELEPORT_NO_CD_DURATION,
    VLAD_CHARGE_MULT,
    VLAD_DAMAGE,
    VLAD_STUN,
)


def _pickup_now(battle, kind: str) -> None:
    battle.pickups.append({"kind": kind, "x": battle.player_pos.x, "y": battle.player_pos.y, "t": 0.0})
    battle._update_pickups(0.0)


def test_rare_potion_sprites_exist_transparent_and_distinct(app):
    a = app.assets
    surfs = {
        "potion": a.potion_surf,
        "heart": a.health_potion_surf,
        "poison": a.poison_potion_surf,
        "rainbow": a.rainbow_potion_surf,
        "speed": a.speed_potion_surf,
        "vlad": a.vlad_potion_surf,
        "teleport": a.teleport_potion_surf,
    }
    raw_hashes = set()
    for name, s in surfs.items():
        assert s is not None, f"missing sprite for {name}"
        assert s.get_size() == (26, 34)
        assert s.get_at((0, 0)).a == 0, f"top-left corner not transparent for {name}"
        raw_hashes.add(pygame.image.tostring(s, "RGBA"))
    assert len(raw_hashes) == len(surfs), "all 7 potion sprites must be visually distinct"


def test_poison_potion_deals_exact_30_damage_every_half_second(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.player_hp = 100.0
    b.invuln_timer = 5.0
    b.shield_timer = 5.0
    b.shield_hp = 50.0
    _pickup_now(b, "poison")
    assert b._poison_dmg_left == POISON_TOTAL_DMG

    # До первого тика 0.5 с урона нет.
    b._update_potion_effects(0.4)
    assert b.player_hp == 100.0

    # 1-й тик: -5 HP.
    b._update_potion_effects(0.11)
    assert b.player_hp == 95.0

    # Ещё 10 шагов по 0.5 с — суммарный урон обязан остановиться РОВНО на 30 (70 HP)!
    for _ in range(10):
        b._update_potion_effects(0.5)
    assert b.player_hp == 70.0
    assert b._poison_dmg_left == 0.0
    # Щит не потрачен: яд внутри, он игнорирует щит и i-frames.
    assert b.shield_hp == 50.0


def test_rainbow_potion_heals_random_hp_and_hp_minus_10_mana(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.max_player_hp = 200.0
    b.max_player_mana = 200.0
    b.player_hp = 50.0
    b.player_mana = 20.0
    _pickup_now(b, "rainbow")

    expected_hp = b._rainbow_hp_left
    expected_mana = b._rainbow_mana_left
    assert RAINBOW_HP_MIN <= expected_hp <= RAINBOW_HP_MAX
    assert expected_mana == expected_hp - 10

    # Прокручиваем все 6 тиков по 0.5 с (плюс запас) — итог обязан совпасть точно до единицы!
    for _ in range(RAINBOW_TICKS + 2):
        b._update_potion_effects(RAINBOW_TICK_SEC)
    assert b.player_hp == 50.0 + expected_hp
    assert b.player_mana == 20.0 + expected_mana
    assert b._rainbow_ticks_left == 0


def test_speed_potion_accelerates_player_and_expires(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.tiktok_enabled = False
    b.boss_stun = 100.0
    b.player_pos.update(0.0, 120.0)
    app.input.held_scancodes.add(pygame.KSCAN_D)
    try:
        b._update_player(0.1, app.input)
        base_dist = b.player_pos.x
        assert base_dist > 0.0

        b.player_pos.update(0.0, 120.0)
        _pickup_now(b, "speed")
        assert b._speed_potion_timer == SPEED_POTION_DURATION
        b._update_player(0.1, app.input)
        boosted_dist = b.player_pos.x
        ratio = boosted_dist / base_dist
        assert abs(ratio - SPEED_POTION_MULT) < 0.08, f"expected ~{SPEED_POTION_MULT}x speed, got {ratio:.3f}"

        # После окончания действия скорость возвращается к норме.
        b._update_player(SPEED_POTION_DURATION + 0.1, app.input)
        assert b._speed_potion_timer == 0.0
        b.player_pos.update(0.0, 120.0)
        b._update_player(0.1, app.input)
        assert abs(b.player_pos.x - base_dist) < max(0.5, PLAYER_SPEED * 0.01)
    finally:
        app.input.held_scancodes.discard(pygame.KSCAN_D)


def test_vlad_potion_refreshes_cd_then_grants_second_charge_then_noop(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    # 1) На перезарядке -> мгновенно перезаряжает (1 заряд).
    b._vlad_cd = 20.0
    b._vlad_extra_charges = 0
    assert b._vlad_total_charges() == 0
    _pickup_now(b, "vlad")
    assert b._vlad_cd == 0.0
    assert b._vlad_total_charges() == 1

    # 2) Уже готов -> даёт второй (бонусный ×0.5) заряд.
    _pickup_now(b, "vlad")
    assert b._vlad_total_charges() == 2

    # 3) Второй заряд уже есть -> ничего не меняет.
    _pickup_now(b, "vlad")
    assert b._vlad_total_charges() == 2

    # 4) Первое нажатие V тратит БОНУСНЫЙ заряд (×0.5: 2.5 с / 120 урона) и НЕ запускает кд основного!
    assert b.trigger_vlad_voice(deal_damage=True) is True
    assert b._vlad_extra_charges == 0
    assert b._vlad_cd == 0.0
    assert b._vlad_total_charges() == 1
    assert abs(b._vlad_blast_t - VLAD_STUN * VLAD_CHARGE_MULT) < 1e-6
    assert abs(b._vlad_dmg_left - VLAD_DAMAGE * VLAD_CHARGE_MULT) < 1e-6
    assert abs(b.boss_stun - VLAD_STUN * VLAD_CHARGE_MULT) < 1e-6

    # 5) Второе нажатие V сразу поверх первого — ДОБАВЛЯЕТ основной заряд (5.0 с / 240 урона), ничего не теряя!
    assert b.trigger_vlad_voice(deal_damage=True) is True
    assert b._vlad_cd == 28.0
    assert b._vlad_total_charges() == 0
    assert abs(b._vlad_blast_t - VLAD_STUN * (1.0 + VLAD_CHARGE_MULT)) < 1e-6
    assert abs(b._vlad_dmg_left - VLAD_DAMAGE * (1.0 + VLAD_CHARGE_MULT)) < 1e-6
    assert abs(b.boss_stun - VLAD_STUN * (1.0 + VLAD_CHARGE_MULT)) < 1e-6
    assert b.trigger_vlad_voice(deal_damage=False) is False

    # 6) Проверяем полный дотик урона бонусного заряда отдельно (ровно 120 урона за 2.5 с):
    b._vlad_blast_t = b._vlad_dmg_left = b._vlad_dmg_shown = 0.0
    b.boss_stun = 0.0
    b._vlad_cd = 15.0
    b._vlad_extra_charges = 1
    start_hp = b.boss_hp
    assert b.trigger_vlad_voice(deal_damage=True) is True
    # Использование бонусного заряда при основном на кд НЕ сбрасывает таймер кд обратно в 28!
    assert b._vlad_cd == 15.0
    for _ in range(30):
        b._update_vlad(0.1)
    assert abs((start_hp - b.boss_hp) - VLAD_DAMAGE * VLAD_CHARGE_MULT) < 1e-3

    # 7) Вне боя (например, при смерти) призыв не тратит заряд:
    b.state = "dead"
    b._vlad_cd = 0.0
    b._vlad_extra_charges = 1
    assert b.trigger_vlad_voice(deal_damage=True) is False
    assert b._vlad_extra_charges == 1
    assert b._vlad_cd == 0.0


def test_teleport_potion_removes_only_blink_cooldown_for_10_seconds(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.player_mana = 100.0
    b.blink_cd = 3.2
    b.parry_cd = 2.0
    _pickup_now(b, "teleport")
    assert b._blink_no_cd_timer == TELEPORT_NO_CD_DURATION
    assert b.blink_cd == 0.0
    # Другие перезарядки не затронуты!
    assert b.parry_cd == 2.0

    # Можно блинкаться подряд без перезарядки!
    assert b.try_blink((120.0, 0.0)) is True
    assert b.blink_cd == 0.0
    assert b.try_blink((240.0, 0.0)) is True
    assert b.blink_cd == 0.0

    # Спустя 10 секунд перезарядка возвращается.
    b._blink_no_cd_timer = 0.0
    b.player_mana = 100.0
    assert b.try_blink((360.0, 0.0)) is True
    assert b.blink_cd == 3.6


def test_crate_can_drop_all_rare_potions_and_draw_works(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    crates = [p for p in b.arena.props if p.kind == "crate"]
    assert crates
    seen = set()
    for i in range(400):
        pr = crates[0]
        pr.alive = True
        pr.hp = 1.0
        b.pickups.clear()
        b._damage_prop(pr, 10.0)
        seen.update(pk["kind"] for pk in b.pickups)
    assert set(RARE_POTIONS).issubset(seen), f"missing rare drops: {set(RARE_POTIONS) - seen}"

    # Проверяем отрисовку всех 5 редких зелий и плашек эффектов на экране.
    b.pickups = [{"kind": k, "x": float(i * 40 - 100), "y": 0.0, "t": 0.2} for i, k in enumerate(RARE_POTIONS)]
    b._poison_dmg_left = 15.0
    b._rainbow_ticks_left = 3
    b._rainbow_hp_left = 20.0
    b._rainbow_mana_left = 15.0
    b._speed_potion_timer = 5.0
    b._blink_no_cd_timer = 7.0
    b._vlad_extra_charges = 1
    b._vlad_cd = 0.0
    surf = pygame.Surface((1280, 720))
    b.draw(surf)
