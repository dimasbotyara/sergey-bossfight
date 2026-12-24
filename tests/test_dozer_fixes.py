# -*- coding: utf-8 -*-
"""Регрессионные тесты для 4 фиксов Дозера: слой над вирусом, скип ТикТока, интервал 30 с, лимит 1..2."""
from __future__ import annotations

import pygame

from game.core.config import MODE_FAMSUL
from game.game.battle import DOZER_MIN_INTERVAL


def test_dozer_drawn_above_virus_window(app, monkeypatch):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    order: list[str] = []
    monkeypatch.setattr(b, "_draw_virus_window", lambda surf: order.append("virus"))
    monkeypatch.setattr(b, "_draw_dozer", lambda surf: order.append("dozer"))
    surf = pygame.Surface((1280, 720))
    b.draw(surf)
    assert "virus" in order and "dozer" in order
    assert order.index("virus") < order.index("dozer")


def test_tiktok_skip_does_not_fire_attack_into_open_dozer(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.battle_time = 60.0
    b.player_mana = 100.0
    b.tiktok_enabled = False
    b._start_dozer()
    pf = b._attack("dozer")
    assert pf is not None
    pf["eyes_open"] = True
    pf["anchor"] = b.player_pos.copy()

    # Игрок закрывает ТикТок кликом ЛКМ (кнопка ещё удерживается):
    b._tiktok_finish()
    assert b._post_tiktok_grace > 0.0
    assert b._wait_attack_release is True
    assert pf["anchor"] is None

    app.input.held_mouse.add(1)
    shots_before = len([p for p in b.projectiles if p.get("from_player")])
    try:
        b._update_player(0.05, app.input)
        assert len([p for p in b.projectiles if p.get("from_player")]) == shots_before
        assert pf.get("doomed_t") is None

        # Даже после истечения таймера, пока ЛКМ не отпущена — выстрела нет:
        b._post_tiktok_grace = 0.0
        b._update_player(0.05, app.input)
        assert len([p for p in b.projectiles if p.get("from_player")]) == shots_before
        assert pf.get("doomed_t") is None
    finally:
        app.input.held_mouse.discard(1)

    # Как только игрок отпустил ЛКМ и кликнул заново — атака работает как обычно:
    b.update(0.016, app.input)
    assert b._wait_attack_release is False
    app.input.held_mouse.add(1)
    try:
        b._update_player(0.05, app.input)
        assert len([p for p in b.projectiles if p.get("from_player")]) > shots_before
    finally:
        app.input.held_mouse.discard(1)


def test_dozer_min_interval_30s_persists_across_song_loop(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.battle_time = 60.0
    b.boss_stun = 0.0
    b._dozer_limit = 2
    b._dozer_count = 0
    b._dozer_cooldown_left = 0.0
    assert b._dozer_can_occur()

    # Первый Дозер запускает скрытый интервал 30 с:
    b._start_dozer()
    assert b._dozer_cooldown_left == DOZER_MIN_INTERVAL
    b.perfs = [p for p in b.perfs if p.get("id") != "dozer"]
    assert not b._dozer_can_occur()

    # Даже если песня пошла на новый круг — 30-секундный интервал НЕ сбрасывается!
    b._reset_rare_attack_limits()
    assert b._dozer_count == 0
    assert b._dozer_cooldown_left == DOZER_MIN_INTERVAL
    assert not b._dozer_can_occur()

    # После истечения 30 с Дозер снова разрешён:
    b._dozer_cooldown_left = 0.0
    assert b._dozer_can_occur()


def test_dozer_limit_random_one_or_two_per_song_loop(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.battle_time = 60.0
    b.boss_stun = 0.0
    b._dozer_cooldown_left = 0.0
    seen = set()
    for _ in range(40):
        b._reset_rare_attack_limits()
        assert b._dozer_limit in (1, 2)
        seen.add(b._dozer_limit)
    assert seen == {1, 2}

    # При лимите 1 второй Дозер запрещён даже при нулевом кд:
    b._dozer_limit = 1
    b._dozer_count = 1
    b._dozer_cooldown_left = 0.0
    assert not b._dozer_can_occur()

    # При лимите 2 второй разрешён (если прошло 30 с), третий — запрещён:
    b._dozer_limit = 2
    b._dozer_count = 1
    assert b._dozer_can_occur()
    b._dozer_count = 2
    assert not b._dozer_can_occur()
