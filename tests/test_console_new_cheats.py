# -*- coding: utf-8 -*-
"""Новые чит-команды консоли, цветной help и высота консоли 65% экрана."""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA
from game.ui.console_docs import COMMANDS_DOC


def test_new_console_cheats_effects_and_reset(app):
    for cmd in ("playerdmg", "damagetaken", "bossdmg", "projspeed", "infinitemana"):
        assert cmd in COMMANDS_DOC

    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.boss_hp = 5000.0
    b.player_hp = 140.0
    b.player_mana = 40.0

    # playerdmg: умножает ТОЛЬКО урон игрока (не Влада/бочек):
    app.console.execute("playerdmg 2.5")
    assert b.cheat_player_dmg_mult == 2.5
    assert b.cheats_used and app.achievements.battle_locked
    assert b.damage_boss(10.0, source="player", quiet=True) == 25.0
    assert b.damage_boss(10.0, source="vlad", quiet=True) == 10.0

    # bossdmg: умножает ВЕСЬ урон по боссу (складывается с playerdmg):
    app.console.execute("bossdmg 2")
    assert b.cheat_boss_dmg_mult == 2.0
    assert b.damage_boss(10.0, source="player", quiet=True) == 50.0
    assert b.damage_boss(10.0, source="vlad", quiet=True) == 20.0

    # damagetaken: умножает входящий урон по игроку:
    app.console.execute("урон_по_игроку 0.5")
    assert b.cheat_damage_taken_mult == 0.5
    hp0 = b.player_hp
    b.invuln_timer = 0.0
    b._hurt_player(20.0, source="test")
    expected_dmg = 20.0 * b._preset()["damage"] * 0.5
    assert abs((hp0 - b.player_hp) - expected_dmg) < 1e-4

    # projspeed: умножает скорость снарядов:
    app.console.execute("скорость_снарядов 0.5")
    assert b.cheat_proj_speed_mult == 0.5
    assert abs(b._proj_speed_mult() - b._preset()["projectile_speed"] * 0.5) < 1e-6

    # infinitemana: держит ману на максимуме и делает способности бесплатными:
    app.console.execute("бесконечная_мана on")
    assert b.cheat_infinite_mana is True
    assert b.player_mana == b.max_player_mana
    assert b._ability_cost(25.0) == 0.0
    assert b._spend_ability(25.0) is True
    assert b.player_mana == b.max_player_mana

    # resetcheats сбрасывает все множители и бесконечную ману:
    app.console.execute("resetcheats")
    assert b.cheat_player_dmg_mult == 1.0
    assert b.cheat_damage_taken_mult == 1.0
    assert b.cheat_boss_dmg_mult == 1.0
    assert b.cheat_proj_speed_mult == 1.0
    assert b.cheat_infinite_mana is False
    # Античит при этом НЕ снимается!
    assert b.cheats_used and app.achievements.battle_locked


def test_console_height_65_percent_and_colored_help(app):
    assert app.console._console_height(720) == int(round(720 * 0.65))
    assert app.console.visible_lines(720) == 14
    app.console.open = True
    app.console.execute("help")
    surf = pygame.Surface((1280, 720))
    app.console.draw(surf)
    app.console.execute("help playerdmg")
    app.console.draw(surf)
