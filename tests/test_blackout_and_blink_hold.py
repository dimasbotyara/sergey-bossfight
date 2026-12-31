# -*- coding: utf-8 -*-
"""Отключачка при трезвости 0: бар трезвости ломается на осколки внутри бара,
меню закрывается — и в бою остаются 10 секунд «ДО ОТКЛЮЧКИ» с замедлением 70%.
Победа над боссом в срок отменяет смерть. Плюс блинк: зажал E — виден круг
дальности, отпустил — прыжок."""
from __future__ import annotations

import pygame
import pytest

from game.core.config import BLINK_RANGE, BLINK_RING_DELAY, MODE_ANYA, MODE_FAMSUL, PLAYER_SPEED
from game.game.sobriety import BLACKOUT_GRACE, BLACKOUT_SLOW_MULT


def _calm_battle(app, mode=MODE_FAMSUL):
    b = app.start_battle(mode, skip_intro=True)
    b.boss_attack_cd = b.comp_attack_cd = b.tiktok_timer = b.roulette_auto_timer = 9999.0
    b.arena.props.clear()
    b.boss_pos.update(-700.0, 0.0)
    b.companion_pos.update(-760.0, 0.0)
    b.player_pos.update(0.0, 0.0)
    b.hazards.clear()
    b.projectiles.clear()
    return b


def _key(app, kind, key=pygame.K_e, sc=pygame.KSCAN_E):
    app.input.feed_event(pygame.event.Event(kind, key=key, scancode=sc, unicode=""))


def _run_until(app, pred, steps=900, dt=0.05):
    for _ in range(steps):
        app.step(dt)
        if pred():
            return True
    return pred()


# ------------------------------------------------------------------ бар: осколки
def test_sobriety_bar_breaks_into_shards_then_blackout_starts(app):
    b = _calm_battle(app)
    b.player_drunk = 90
    o = b.start_roulette()
    o.round.deal(fixed_ids=["hellmouth", "hellquila", "hellspirytus"])
    o.round.select(o.round.drink_ids().index("hellspirytus"))
    o.do_lock_in()
    assert b.state == "fight" and b._blackout_t is None   # в баре смерти нет — сначала пьём

    assert _run_until(app, lambda: o.phase == "break")
    assert b.state == "fight"                              # даже когда бар ломается — ещё живы
    o.draw(app.canvas)
    assert len(o._bar_shards) == o.BREAK_SHARDS            # бар буквально разлетелся на куски

    assert _run_until(app, lambda: o.closed)
    assert b.roulette is None and b.state == "fight"       # меню закрыто, снова бой
    assert _run_until(app, lambda: b._blackout_t is not None, steps=40)  # бой стартует отключачку
    assert b.sobriety == 0 and b._blackout_t <= BLACKOUT_GRACE


def test_normal_drink_does_not_break_bar(app):
    b = _calm_battle(app)
    b.player_drunk = 10
    o = b.start_roulette()
    o.round.deal(fixed_ids=["water", "hellmouth", "hellquila"])
    o.round.select(o.round.drink_ids().index("water"))
    o.do_lock_in()
    saw_result_exit = False
    for _ in range(900):
        app.step(0.05)
        saw_result_exit = saw_result_exit or o.phase == "result_exit"
        if o.closed:
            break
    assert saw_result_exit and o.closed
    assert b._blackout_t is None and b.state == "fight"


# ------------------------------------------------------------------ отключачка в бою
def test_blackout_slows_movement_by_70_percent(app):
    b = _calm_battle(app)
    b.player_drunk = 100
    app.step(0.1)
    assert b._blackout_t is not None
    app.input.held_scancodes.add(pygame.KSCAN_D)
    for _ in range(120):
        app.step(1 / 60)
    app.input.held_scancodes.discard(pygame.KSCAN_D)
    assert b._drunk_velocity.length() == pytest.approx(PLAYER_SPEED * BLACKOUT_SLOW_MULT, abs=25)
    assert b.player_pos.x > 80   # реально ползём, но заметно медленнее обычной скорости


def test_killing_boss_on_the_last_tick_cancels_blackout_death(app):
    b = _calm_battle(app)
    b.player_drunk = 100
    b._blackout_t = 0.05
    b.boss_hp = 0.0
    assert b._tick_blackout(0.1) is True
    # Состояние победы: "victory" или "finisher" (с новым эффектом добивания)
    assert b.state in ("victory", "finisher") and b.player_hp > 0


def test_blackout_timeout_death_and_bar_blocked(app):
    b = _calm_battle(app)
    b.player_drunk = 100
    app.step(0.1)
    assert b._blackout_t is not None
    assert b.start_roulette() is None                    # в отключачку в бар не сесть
    assert b.state == "fight"
    b._blackout_t = 0.05
    app.step(0.1)
    assert b.state == "dead" and b._death_cause == "blackout" and b.player_hp == 0


def test_blackout_countdown_text_in_hud(app):
    b = _calm_battle(app)
    b.player_drunk = 100
    app.step(0.1)
    assert b._blackout_t is not None
    surf = pygame.Surface((1280, 720))
    b._draw_hud(surf)
    # под полосой босса по центру должна быть красная надпись отключачки (ищем красные пиксели)
    reds = 0
    for y in range(120, 180, 2):
        for x in range(440, 840, 2):
            r, g, bl, _a = surf.get_at((x, y))
            if r > 200 and g < 130 and bl < 130:
                reds += 1
    assert reds > 20, "надписи «ДО ОТКЛЮЧКИ» не видно в HUD"


# ------------------------------------------------------------------ блинк: зажал — целься
def test_hold_e_shows_ring_then_release_blinks(app, monkeypatch):
    b = _calm_battle(app, mode=MODE_ANYA)
    monkeypatch.setattr(b, "mouse_world_pos", lambda: (100.0, 0.0))
    _key(app, pygame.KEYDOWN)
    for _ in range(int((BLINK_RING_DELAY + 0.2) * 60)):
        app.step(1 / 60)
    assert b.blink_cd == 0.0 and tuple(b.player_pos) == pytest.approx((0.0, 0.0), abs=0.5), \
        "пока E зажата — прыжка нет"

    surf = pygame.Surface((1280, 720))
    surf.fill((90, 130, 80))
    b._draw_blink_range(surf)
    centre = b.camera.world_to_screen_xy(b.player_pos.x, b.player_pos.y)
    inside = (int(centre[0] + BLINK_RANGE * 0.5 * b.camera.zoom), int(centre[1]))
    px = surf.get_at(inside)
    assert px.g > 130 and px[1] > px.r, f"круга дальности не видно при зажатой E: {px}"

    _key(app, pygame.KEYUP)
    app.step(1 / 60)
    assert b.blink_cd == pytest.approx(3.6)
    assert tuple(b.player_pos) == pytest.approx((100.0, 0.0), abs=0.5)


def test_ring_hidden_while_blink_on_cooldown(app):
    b = _calm_battle(app, mode=MODE_ANYA)
    b.blink_cd = 2.0
    b._blink_hold = BLINK_RING_DELAY + 1.0
    surf = pygame.Surface((1280, 720))
    surf.fill((90, 130, 80))
    b._draw_blink_range(surf)
    centre = b.camera.world_to_screen_xy(b.player_pos.x, b.player_pos.y)
    inside = (int(centre[0] + BLINK_RANGE * 0.5), int(centre[1]))
    assert surf.get_at(inside) == (90, 130, 80, 255), "на кулдауне круг дальности не рисуем"
