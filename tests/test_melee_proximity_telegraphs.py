# -*- coding: utf-8 -*-
"""Ближний удар Сергея в упор поверх лимита атак + честность телеграфов.

По ТЗ пользователя: вплотную подошёл — Сергей бьёт ладошкой даже при занятом
слоте и идущей другой атаке, но с замахом 0.72 с и красным сектором, из которого
можно уйти. Атаки не должны бить заметно шире/длиннее показанной зоны уклонения.
"""
from __future__ import annotations

import pygame
import pytest

from game.core.config import MODE_ANYA
from game.game.battle import MELEE_PROXIMITY_COOLDOWN, MELEE_PROXIMITY_RANGE
from tests.helpers import step


def _battle(app, difficulty="story"):
    app.settings.set("difficulty", difficulty, save=False)
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.boss_attack_cd = 9999.0
    b.comp_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    b.invuln_timer = 0.0
    return b


def test_proximity_melee_fires_over_limit_and_keeps_current_attack(app):
    b = _battle(app, "story")  # лимит сложностей story = 1 одновременная атака
    assert b._preset()["attacks"] == 1
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(120, 0)
    assert b.trigger_attack("eye_lasers")
    assert len(b.perfs) == 1  # слот занят лучами
    b._melee_proximity_cd = 0.0
    b._update_boss(1 / 60)
    melee = b._attack("melee_smack")
    assert melee is not None, "в упор Сергей обязан замахнуться ладошкой поверх лимита"
    assert melee["proximity"] is True
    assert melee["windup"] == pytest.approx(0.72), "ближний удар — только с замахом для уклонения"
    assert melee["phase"] == "windup"
    assert b._attack("eye_lasers") is not None, "текущая атака не вытесняется, а идёт дальше"
    assert len(b.perfs) == 2
    assert b._melee_proximity_cd == pytest.approx(MELEE_PROXIMITY_COOLDOWN, abs=0.05)
    # Второй одновременный melee не спавнится:
    b._melee_proximity_cd = 0.0
    b._update_boss(1 / 60)
    assert len([pf for pf in b.perfs if pf["id"] == "melee_smack"]) == 1


def test_proximity_melee_waits_for_range_and_cooldown(app):
    b = _battle(app, "story")
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(MELEE_PROXIMITY_RANGE + 120, 0)
    b._melee_proximity_cd = 0.0
    b._update_boss(1 / 60)
    assert b._attack("melee_smack") is None, "далеко — ближнего удара в упор быть не должно"


def test_melee_sector_can_be_dodged_during_windup_but_hits_if_staying(app):
    # Уклонение: ушёл за спину сектора во время замаха — промах.
    b = _battle(app, "story")
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(120, 0)
    b._melee_proximity_cd = 0.0
    b._update_boss(1 / 60)
    assert b._attack("melee_smack") is not None
    b.player_pos = pygame.Vector2(-150, 0)  # сектор смотрит на восток, игрок — на западе
    for _ in range(70):
        b._update_boss(1 / 60)
    assert b.player_hp == b.max_player_hp, "вышедший из красного сектора игрок не должен получить удар"

    # Остался в секторе — удар прилетает после замаха:
    b2 = _battle(app, "story")
    b2.boss_pos = pygame.Vector2(0, 0)
    b2.player_pos = pygame.Vector2(120, 0)
    b2._melee_proximity_cd = 0.0
    b2._update_boss(1 / 60)
    assert b2._attack("melee_smack") is not None
    hp0 = b2.player_hp
    for _ in range(70):
        b2._update_boss(1 / 60)
    assert b2.player_hp < hp0, "стоящий в секторе игрок обязан получить удар ладошкой"


def test_charge_dash_hitbox_matches_drawn_corridor(app):
    b = _battle(app, "normal")
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(400, 0)
    assert b.trigger_attack("charge_dash")
    pf = b._attack("charge_dash")
    pf["t"] = pf["windup"]
    pf["phase"] = "dash"
    # Игрок ВЫШЕ коридора на 80px (ноги): центр игрока вне честной полосы 112px.
    b.player_pos = pygame.Vector2(30, -80)
    b._tick_attack(pf, 0.001)
    assert b.player_hp == b.max_player_hp, "вне нарисованного коридора таран бить не должен"
    # Контроль: игрок по центру полосы — таран задевает:
    b2 = _battle(app, "normal")
    b2.boss_pos = pygame.Vector2(0, 0)
    b2.player_pos = pygame.Vector2(400, 0)
    assert b2.trigger_attack("charge_dash")
    pf2 = b2._attack("charge_dash")
    pf2["t"] = pf2["windup"]
    pf2["phase"] = "dash"
    b2.player_pos = pygame.Vector2(30, 0)
    b2._tick_attack(pf2, 0.001)
    assert b2.player_hp < b2.max_player_hp


def test_boss_landing_hits_only_inside_drawn_ellipse(app):
    b = _battle(app, "normal")
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(400, 120)
    assert b.trigger_attack("boss_landing")
    # В 120px выше точки посадки: старый круг r=155 бил бы, нарисованный эллипс (0.58r) — нет.
    b.player_pos = pygame.Vector2(400, 0)
    step(app, 85, draw=False)
    assert b.player_hp == b.max_player_hp, "выше нарисованного эллипса приземление бить не должно"


def test_countdown_slam_hits_only_inside_drawn_ellipse(app):
    b = _battle(app, "normal")
    b.hazards = [{"kind": "countdown_slam", "x": 0.0, "y": 0.0, "t": 0.47, "warn_dur": 0.48,
                  "r": 100.0, "dmg": 18.0, "exploded": False, "count": 3}]
    b.player_pos = pygame.Vector2(0, 82)  # эллипс рисуется с полуосью 62 по Y (+радиус игрока)
    b._update_hazards(0.02)
    assert b.hazards[0]["exploded"] is True
    assert b.player_hp == b.max_player_hp, "ниже нарисованного кольца удар не должен доставать"
    # Внутри эллипса — достаёт:
    b.invuln_timer = 0.0
    b.hazards = [{"kind": "countdown_slam", "x": 0.0, "y": 0.0, "t": 0.47, "warn_dur": 0.48,
                  "r": 100.0, "dmg": 18.0, "exploded": False, "count": 3}]
    b.player_pos = pygame.Vector2(0, 40)
    b._update_hazards(0.02)
    assert b.player_hp < b.max_player_hp
