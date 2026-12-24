# -*- coding: utf-8 -*-
"""Скриптовые атаки по таймингу DEMON'S SHOT (только Фам Суль):
«Салют пробок» — ровно 3 пробки веером, до 10 отскоков от края арены;
«Лимонадный потоп» — огромные лужи, забирают трезвость вместо HP."""
from __future__ import annotations

import math

import pygame
import pytest

from game.audio.music_timing import DEMONS_DURATION, SONG_SCRIPT_CUES
from game.core.config import ARENA_SAFE_RADIUS, ENEMY_DAMAGE_BASE_MULT, MODE_ANYA, MODE_FAMSUL
from game.data.codex_data import ALL_CODEX_IDS, CODEX_MAP


def _corks(b):
    return [p for p in b.projectiles if p.get("kind") == "cork" and not p.get("from_player")]


def test_cork_salute_is_exactly_three_corks_with_ten_bounces(app):
    # Скорость пробок зависит от сложности — фиксируем «Честный 67», чтобы цифры были стабильны.
    app.settings.set("difficulty", "normal", save=False)
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 9999.0
    assert b.trigger_attack("cork_salute")
    corks = _corks(b)
    assert len(corks) == 3, "салют — ровно три пробки!"
    for pr in corks:
        assert pr["bounces_left"] == 10
        assert pr.get("giant") is True
        assert pr["r"] == 50.0 and pr["dmg"] == 30.0
        assert math.hypot(pr["vx"], pr["vy"]) == pytest.approx(360.0, abs=6.0)
    assert app.assets.cork_surf.get_size() == (26, 18)
    assert app.assets.cork_giant_surf.get_size() == (130, 90)
    assert min(math.hypot(a["x"] - c["x"], a["y"] - c["y"])
               for i, a in enumerate(corks) for c in corks[i + 1:]) >= 50.0
    assert "cork_salute" in app.profile.data["discovered_attacks"]
    # Отскок от круглого края: скорость разворачивается, счётчик уменьшается:
    pr = corks[0]
    lim = ARENA_SAFE_RADIUS - pr["r"]
    pr["x"], pr["y"] = lim - 5.0, 0.0
    pr["vx"], pr["vy"] = 300.0, 0.0
    b.player_pos = pygame.Vector2(-400.0, 300.0)
    b._update_projectiles(0.1)
    assert pr["bounces_left"] == 9
    assert pr["vx"] < 0


def test_lemonade_flood_drains_sobriety_not_hp(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 9999.0
    assert b.trigger_attack("lemonade_flood")
    puddles = [h for h in b.hazards if h.get("kind") == "lemonade"]
    assert len(puddles) == 3
    assert all(h["r"] >= 170.0 for h in puddles), "потоп должен быть заметно больше обычной лужи (было 92)"
    hz = puddles[0]
    b.player_pos = pygame.Vector2(hz["x"], hz["y"])
    hp0 = b.player_hp
    b.player_drunk = 0.0
    # Фаза предупреждения: ещё не работает:
    hz["t"] = 0.1
    b._update_hazards(0.3)
    assert b.player_drunk == 0.0
    # Активная фаза: трезвость уходит, HP — нет:
    hz["t"] = hz["warn_dur"] + 0.1
    b._update_hazards(0.9)
    assert b.player_drunk >= 5.0
    assert b.sobriety < 100.0
    assert b.player_hp == pytest.approx(hp0), "лимонад не должен бить по здоровью!"


def test_song_script_cues_fire_on_song_time_only_in_famsul(app):
    # Данные скрипта валидны и привязаны к песне:
    for cue in SONG_SCRIPT_CUES:
        assert 0.0 <= cue["t"] < DEMONS_DURATION
        assert cue["attack"] in ALL_CODEX_IDS
        assert CODEX_MAP[cue["attack"]]["mode"] == "famsul"
    # Скриптовые атаки НЕ в случайной ротации (только по таймингу песни):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    picks = {b._pick_next_attack() for _ in range(300)}
    script_only = {"cork_salute", "lemonade_flood", "countdown_slams", "rave_spiral"}
    assert not script_only.intersection(picks)

    b.invuln_timer = 9999.0
    app.music.song_time = 16.0
    b._song_script_prev = None
    b._update_song_script(0.016)                    # инициализация prev, без срабатываний
    assert not _corks(b)
    app.music.song_time = 16.35                     # пересечение ТРИГГЕРА cue 17.30 минус 1 с = 16.30 (старт дропа №1)
    b._update_song_script(0.016)
    assert b.perf is not None and b.perf["id"] == "cork_salute"
    assert len(_corks(b)) == 3
    # Переход через границу лупа не стреляет залпом всех cue разом:
    b.perf = None
    b.projectiles.clear()
    b._song_script_prev = 255.0
    app.music.song_time = DEMONS_DURATION + 0.5     # pos=0.5 после wrap
    b._update_song_script(0.016)
    assert not _corks(b)
    app.music.song_time = DEMONS_DURATION + 78.1    # pos=78.1: cue 78.02 пересечён уже в новом лупе
    b._update_song_script(0.016)
    assert len(_corks(b)) == 3

    # В режиме Ани скрипт песни молчит полностью:
    ba = app.start_battle(MODE_ANYA, skip_intro=True)
    ba._song_script_prev = 17.0
    app.music.song_time = 17.35
    ba._update_song_script(0.016)
    assert ba.perfs == [] and not _corks(ba)


def test_song_cue_fires_at_once_on_top_of_active_attacks(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.cheat_god = True
    assert b.trigger_attack("eye_lasers")
    assert b.trigger_attack("bullet_ring")
    b._song_script_prev = 16.0
    app.music.song_time = 16.35                     # триггер cue 17.30 (минус 1 с) — салют, пока идут две атаки
    b._update_song_script(0.016)
    assert len(_corks(b)) == 3
    assert [pf["id"] for pf in b.perfs] == ["eye_lasers", "bullet_ring", "cork_salute"]
    assert b.boss_stem == "lasers", "салют не уводит лучи со стикера, из глаз которого они бьют"


def test_song_cue_attacks_do_not_wait_for_stun(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.cheat_god = True
    assert b.trigger_attack("bullet_ring")
    b.boss_stun = 5.0
    b._song_script_prev = 74.90
    app.music.song_time = 75.02                     # триггер cue 75.95 минус 1 с = 74.95 пересечён
    b._update_song_script(0.016)
    b._update_boss(0.1)
    # Отсчёт идёт по музыке, а обычная атака оглушённого Сергея стоит на паузе:
    assert b._attack("countdown_slams")["t"] == pytest.approx(0.1)
    assert b._attack("bullet_ring")["t"] == 0.0
    assert any(h["kind"] == "countdown_slam" for h in b.hazards)


def test_song_script_no_catchup_when_starting_mid_song(app):
    # Практика с оффсетом 100с: пройденные cue (17.3, 78.02) задним числом не прилетают,
    # ближайший следующий (108.57 минус 1 с = 107.57 — лимонадный потоп) срабатывает по-честному:
    b = app.start_battle(MODE_FAMSUL, skip_intro=True, start_song_offset=100.0)
    b.invuln_timer = 9999.0
    b._update_song_script(0.016)
    assert b.perfs == [] and b.hazards == []
    app.music.song_time = 107.4
    b._update_song_script(0.016)
    assert b.perfs == [] and b.hazards == []
    app.music.song_time = 107.7
    b._update_song_script(0.016)
    assert b.perf is not None and b.perf["id"] == "lemonade_flood"
    assert any(h.get("kind") == "lemonade" for h in b.hazards)


def test_countdown_is_three_telegraphed_slams_and_hurts_on_impact(app):
    # Урон зависит от сложности — фиксируем «Честный 67».
    app.settings.set("difficulty", "normal", save=False)
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    assert b.trigger_attack("countdown_slams")
    assert b.perf is not None and b.perf["id"] == "countdown_slams"

    # По первому биту появляется круг с цифрой 3, но урона до конца телеграфа нет:
    b._tick_performance(0.10)
    slams = [h for h in b.hazards if h.get("kind") == "countdown_slam"]
    assert len(slams) == 1 and slams[0]["count"] == 3
    first = slams[0]
    b.player_pos = pygame.Vector2(first["x"], first["y"])
    hp0 = b.player_hp
    b._update_hazards(0.47)
    assert b.player_hp == pytest.approx(hp0)
    b._update_hazards(0.02)
    assert first["exploded"]
    assert b.player_hp == pytest.approx(hp0 - 18.0 * ENEMY_DAMAGE_BASE_MULT)

    # Следующие две цифры запускаются по очереди, а не кучей:
    b.player_pos = pygame.Vector2(-250.0, 220.0)
    b._tick_performance(0.57)
    assert len([h for h in b.hazards if h.get("kind") == "countdown_slam"]) == 2
    b._tick_performance(0.57)
    slams = [h for h in b.hazards if h.get("kind") == "countdown_slam"]
    assert sorted(h["count"] for h in slams) == [1, 2, 3]


def test_new_events_fire_on_their_song_cues_and_only_in_famsul(app):
    for attack_id in ("countdown_slams", "rave_spiral"):
        assert CODEX_MAP[attack_id]["mode"] == MODE_FAMSUL
    cue_times = {cue["attack"]: cue["t"] for cue in SONG_SCRIPT_CUES}
    assert cue_times["countdown_slams"] == pytest.approx(75.95)
    assert cue_times["rave_spiral"] == pytest.approx(232.0)

    # Новый отсчёт — ЗА СЕКУНДУ до музыкального cue 75.95 (триггер 74.95), не раньше:
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b._song_script_prev = 74.90
    app.music.song_time = 74.94
    b._update_song_script(0.016)
    assert b.perf is None
    app.music.song_time = 75.02
    b._update_song_script(0.016)
    assert b.perf is not None and b.perf["id"] == "countdown_slams"

    # Новая спираль — на финальном cue 232.0 минус 1 с (триггер 231.0); первый тик выпускает две цветные руки:
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b._song_script_prev = 230.90
    app.music.song_time = 231.04
    b._update_song_script(0.016)
    assert b.perf is not None and b.perf["id"] == "rave_spiral"
    b._tick_performance(0.08)
    orbs = [p for p in b.projectiles if p.get("kind") == "orb"]
    assert len(orbs) == 2
    assert all(p["dmg"] == 12.0 for p in orbs)
    assert len({p["orb_color"] for p in orbs}) == 2

    # Сами новые атаки не запускаются и не открывают новых записей кодекса в режиме Ани:
    already_discovered = set(app.profile.data["discovered_attacks"])
    ba = app.start_battle(MODE_ANYA, skip_intro=True)
    assert not ba.trigger_attack("countdown_slams")
    assert not ba.trigger_attack("rave_spiral")
    assert set(app.profile.data["discovered_attacks"]) == already_discovered
