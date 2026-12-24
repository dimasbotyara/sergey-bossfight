# -*- coding: utf-8 -*-
"""Новые атаки волны «67 OKAK»: тройной заряд, телега-скриншоты, нейро-орбы,
пробки-рикошеты (только Фам Суль), разделяшки, приземление, фантом-клон, вихрь «67»,
мутаторы фаз — и честный фикс розового/очкастого лазера (DPS тиками, щит не тает,
красная линия-прицел преследует игрока, луч догоняет медленно).
"""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import ARENA_SAFE_RADIUS, ENEMY_DAMAGE_BASE_MULT, MODE_ANYA, MODE_FAMSUL
from game.data.codex_data import COMMON_CODEX_IDS, CODEX_MAP
from tests.helpers import step


def _battle(app, mode=MODE_ANYA):
    # Тесты меряют абсолютный урон — фиксируем сложность.
    app.settings.set("difficulty", "normal", save=False)
    b = app.start_battle(mode, skip_intro=True)
    b.boss_attack_cd = 9999.0
    b.comp_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    return b


# --------------------------------------------------------------- лазер-фикс
def test_nerd_beam_red_sight_turns_as_slowly_as_the_beam(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(300, 0)
    b.invuln_timer = 9999.0
    assert b.trigger_attack("nerd_beam")
    pf = b.perf
    assert pf["windup"] == 1.0 and pf["telegraph"] == "red_tracking"
    assert pf["track_speed"] <= 0.40, "луч больше не должен догонять со скоростью 0.95 рад/с!"
    # Красная линия-прицел ведёт игрока, но поворачивается не быстрее самого луча:
    b.player_pos = pygame.Vector2(120, 340)
    start = pf["angle"]
    step(app, 30, draw=False)          # полсекунды замаха
    want = math.atan2(b.player_pos.y - (b.boss_pos.y - 98.0), b.player_pos.x - b.boss_pos.x)
    assert abs(b._ang_diff(pf["angle"], start)) == pytest.approx(pf["track_speed"] * 0.5, abs=0.01)
    assert abs(b._ang_diff(want, pf["angle"])) < abs(b._ang_diff(want, start)), "но всё же ведёт игрока"
    assert b.player_hp == 140.0, "во время предупреждения урона быть не должно"


def test_nerd_beam_does_not_depend_on_boss_phase(app):
    snapshots = []
    for phase in (1, 2, 3):
        b = _battle(app)
        b.boss_phase = phase
        b.boss_pos = pygame.Vector2(0, 0)
        b.player_pos = pygame.Vector2(300, 0)
        assert b.trigger_attack("nerd_beam")
        pf = b.perf
        snapshots.append((pf["track_speed"], pf["windup"], pf["dur"], pf["half_w"]))
    assert snapshots[0] == snapshots[1] == snapshots[2]
    assert snapshots[0][0] == pytest.approx(0.34)


def test_beam_damage_is_honest_dps_and_shield_survives(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(300, -76)
    b.invuln_timer = 0.0
    assert b.trigger_attack("nerd_beam")
    step(app, 62, draw=False)          # ~1.03 с: предупреждение + начало огня
    assert b.player_hp == 140.0
    step(app, 60, draw=False)          # 1 секунда огня вплотную к лучу
    # Честные ~34 DPS: за секунду не больше ~45 урона, а НЕ стабильные -60:
    assert 20.0 <= b.damage_taken <= 45.0, f"луч за секунду снёс {b.damage_taken}, ожидался честный DPS ~34"
    app.draw(app.canvas)               # отрисовка красной линии и луча не падает


def test_beam_ticks_do_not_melt_shield_instantly(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(300, -76)
    b.invuln_timer = 0.0
    b.shield_timer = 10.0
    b.shield_hp = 45.0
    assert b.trigger_attack("nerd_beam")
    step(app, 122, draw=False)
    assert b.player_hp == 140.0, "щит обязан держать луч хотя бы секунду"
    assert 5.0 < b.shield_hp < 30.0, f"щит тает тиками по 8.5, осталось {b.shield_hp} из 45 (раньше — 0 за 4 кадра)"


# --------------------------------------------------------------- тройной заряд
def test_triple_charge_uses_lasers3_eyes_and_three_stages(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(320, -60)
    assert b.trigger_attack("triple_charge")
    assert b.boss_stem == "lasers3"
    eyes = b.eye_world_positions("lasers3")
    assert len(eyes) == 2 and all(ey < b.boss_pos.y - 40 for (_ex, ey) in eyes), eyes
    step(app, 3, draw=True)
    # Ставим игрока ровно на луч левого глаза стадии 0:
    ex, ey = eyes[0]
    ang = b.perf["angles"][0]
    b.player_pos = pygame.Vector2(ex + math.cos(ang) * 320, ey + math.sin(ang) * 320 + 22)
    b.invuln_timer = 0.0
    step(app, 57, draw=False)          # огонь стадии 0 (0.55–1.05 с): первый тик луча на 0.25 с огня
    assert b.damage_taken > 0.0, "первая стадия тройного заряда должна бить по линии"
    # Доходим до стадии «оба глаза» и рисуем — без падений:
    b.invuln_timer = 9999.0
    step(app, 110, draw=True)
    info = b._laser_world_info()
    assert info is not None and info["stem"] == "lasers3"


# --------------------------------------------------------------- телега-скриншоты
def test_telegram_cards_rect_area_and_corner_safety(app):
    b = _battle(app)
    b.player_pos = pygame.Vector2(200, 100)
    assert b.trigger_attack("telegram_cards")
    cards = [h for h in b.hazards if h["kind"] == "telegram_card"]
    assert len(cards) == 6 and b.perf is None
    app.draw(app.canvas)

    # Углы прямоугольника безопасны, центр — нет:
    for px, py, hurts in ((0.0, 0.0, True), (155.0, 0.0, False), (0.0, 110.0, False)):
        b.hazards = [{"kind": "telegram_card", "x": 0.0, "y": 0.0, "t": 1.35, "fall_dur": 1.35,
                      "hw": 88.0, "hh": 62.0, "dmg": 19.0, "shot": 0, "rot": 0.0, "exploded": False}]
        b.player_pos = pygame.Vector2(px, py)
        b.invuln_timer = 0.0
        hp0 = b.player_hp
        b._update_hazards(1.0 / 60.0)
        if hurts:
            assert b.player_hp < hp0, "центр карточки обязан бить"
        else:
            assert b.player_hp == hp0, f"точка {(px, py)} вне прямоугольника — урона быть не должно"
        b.player_hp = 140.0
        b.invuln_timer = 0.0


# --------------------------------------------------------------- нейро-орбы
def test_neuro_orbs_steer_toward_player_but_reflectable(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(400, 0)
    b.invuln_timer = 9999.0
    assert b.trigger_attack("neuro_orbs")
    step(app, 16, draw=False)
    neus = [p for p in b.projectiles if p["kind"] == "neuro"]
    assert neus, "нейро-орбы должны были вылететь"
    pr = neus[0]
    assert pr.get("homing", 0) > 0.5
    # Игрок резко уходит вбок — орб подруливает за ним:
    b.player_pos = pygame.Vector2(pr["x"] + 40, pr["y"] + 380)
    a_before = math.atan2(pr["vy"], pr["vx"])
    to_p = math.atan2((b.player_pos.y - 28) - pr["y"], b.player_pos.x - pr["x"])
    step(app, 30, draw=False)
    a_after = math.atan2(pr["vy"], pr["vx"])
    assert abs(b._ang_diff(to_p, a_after)) < abs(b._ang_diff(to_p, a_before)), "нейро-орб обязан довернуть к игроку"
    assert b._can_reflect(pr), "нейро-орбы можно отразить парированием после созревания"
    app.draw(app.canvas)


# --------------------------------------------------------------- пробки (только Фам Суль)
def test_famsul_corks_bounce_10_times_only_in_famsul_mode(app):
    assert CODEX_MAP["famsul_corks"]["mode"] == MODE_FAMSUL
    assert "famsul_corks" not in COMMON_CODEX_IDS

    ba = _battle(app, MODE_ANYA)
    for _ in range(120):
        assert ba._pick_next_attack() != "famsul_corks", "пробки не должны выпадать против Ани!"

    bf = _battle(app, MODE_FAMSUL)
    bf.invuln_timer = 9999.0
    assert bf.trigger_attack("famsul_corks")
    step(app, 16, draw=False)
    corks = [p for p in bf.projectiles if p["kind"] == "cork"]
    assert corks and corks[0]["bounces_left"] == 10
    # Прямой рикошет-тест: пробка у края арены отскакивает внутрь и тратит отскок:
    pr = corks[0]
    pr["x"], pr["y"] = ARENA_SAFE_RADIUS - 30.0, 0.0
    pr["vx"], pr["vy"] = 320.0, 0.0
    pr["from_player"] = False
    step(app, 8, draw=False)
    assert pr["bounces_left"] < 10 and pr["vx"] < 0, "пробка обязана отскочить от края внутрь"
    assert math.hypot(pr["x"], pr["y"]) <= ARENA_SAFE_RADIUS + 1.0
    app.draw(app.canvas)


# --------------------------------------------------------------- разделяшки
def test_split_orbs_split_into_three_children(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(500, 200)
    b.invuln_timer = 9999.0
    assert b.trigger_attack("split_orbs")
    step(app, 95, draw=False)          # первый орб: вылет 0.2 с + разделение на 1.05 с
    children = [p for p in b.projectiles if p["kind"] == "orb" and p.get("orb_color") == (120, 255, 170)]
    assert len(children) == 3, f"разделяшка должна дать веер из 3 детей, есть {len(children)}"
    app.draw(app.canvas)


# --------------------------------------------------------------- приземление
def test_boss_landing_jumps_to_snapshot_and_slams(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(400, 120)
    b.invuln_timer = 0.0
    assert b.trigger_attack("boss_landing")
    target = b.perf["target"]
    assert target == pygame.Vector2(400, 120)
    step(app, 40, draw=False)
    assert b._boss_z > 100.0, "в воздушной фазе Сергей обязан быть в воздухе"
    b.player_pos = pygame.Vector2(400, 460)   # убежал с точки посадки
    app.draw(app.canvas)
    step(app, 45, draw=False)
    assert b.perf["landed"] and b._boss_z == 0.0
    assert b.boss_pos.distance_to(target) < 1.0
    assert b.player_hp == 140.0, "убежавший с точки игрок не должен получить урон приземления"

    # Второй заход: игрок остался на точке — получает удар:
    b.perf = None
    b.player_pos = pygame.Vector2(400, 120)
    b.invuln_timer = 0.0
    assert b.trigger_attack("boss_landing")
    step(app, 80, draw=False)
    assert b.player_hp <= 140.0 - 20.0 * ENEMY_DAMAGE_BASE_MULT, f"стоящий на точке посадки должен получить урон, hp={b.player_hp}"


# --------------------------------------------------------------- фантом-клон
def test_phantom_clone_warns_then_dashes_through_player(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(150, -5)
    b.player_pos = pygame.Vector2(0, 175)
    b.invuln_timer = 0.0
    assert b.trigger_attack("phantom_clone")
    assert b.perf["stage"] == "warn" and b.perf["max_dashes"] == 1
    clone0 = b.perf["clone_pos"].copy()
    app.draw(app.canvas)               # warn-коридор и полупрозрачный фантом
    step(app, 88, draw=False)          # warn 0.85 с + рывок 720 px/s сквозь игрока
    assert b.perf["dashed"] > 0.0
    assert b.perf["clone_pos"].distance_to(clone0) > 150.0, "фантом обязан пробежать дистанцию"
    assert b.player_hp < 140.0, "фантом проходит ровно через игрока — должен задеть"
    # Мутатор фазы 2: два тарана:
    b.perf = None
    b.boss_phase = 2
    assert b.trigger_attack("phantom_clone")
    assert b.perf["max_dashes"] == 2


# --------------------------------------------------------------- вихрь «67»
def test_vortex_67_pulls_player_and_explodes(app):
    b = _battle(app)
    b.boss_pos = pygame.Vector2(-400, 0)
    b.player_pos = pygame.Vector2(150, 0)
    assert b.trigger_attack("vortex_67")
    vortexes = [h for h in b.hazards if h["kind"] == "vortex"]
    assert len(vortexes) == 1 and b.boss_phase == 1
    hz = vortexes[0]
    hz["t"] = hz["warn_dur"] + 0.05    # активная воронка
    b.invuln_timer = 0.0
    step(app, 30, draw=True)           # отрисовка спиралей «67»
    dist_after = math.hypot(b.player_pos.x - hz["x"], b.player_pos.y - hz["y"])
    assert dist_after < 140.0, f"вихрь должен затянуть игрока ближе к центру, дистанция {dist_after:.0f}"
    # Взрыв в конце жизни воронки бьёт стоящих в круге:
    hz["t"] = hz["warn_dur"] + hz["dur"] + 0.01
    b.player_pos = pygame.Vector2(hz["x"], hz["y"])
    b.invuln_timer = 0.0
    hp0 = b.player_hp
    b._update_hazards(1.0 / 60.0)
    assert b.player_hp == pytest.approx(hp0 - 20.0 * ENEMY_DAMAGE_BASE_MULT)
    # Мутатор фазы 3: две воронки:
    b.hazards = []
    b.boss_phase = 3
    assert b.trigger_attack("vortex_67")
    assert len([h for h in b.hazards if h["kind"] == "vortex"]) == 2


# --------------------------------------------------------------- мутаторы фаз
def test_phase3_mutators_strengthen_existing_attacks(app):
    b = _battle(app)
    b.boss_phase = 3
    assert b.trigger_attack("bullet_ring") and b.perf["rings_max"] == 5
    b.perf = None
    assert b.trigger_attack("spiral_mana") and b.perf["arms"] == 3
    b.perf = None
    assert b.trigger_attack("shmup_fan") and b.perf["bursts_max"] == 6
    b.perf = None
    b.boss_phase = 1
    assert b.trigger_attack("bullet_ring") and b.perf["rings_max"] == 4
