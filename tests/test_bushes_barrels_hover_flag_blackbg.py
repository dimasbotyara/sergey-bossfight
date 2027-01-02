# -*- coding: utf-8 -*-
"""Кусты процедурные; бочка бьёт игрока ТОЛЬКО вблизи; hover в шот-рулетке;
флаг Израиля настоящий (звезда Давида); чёрный фон вместо прозрачности не появляется;
«-0.5с» в ТикТоке — только всплывающим текстом в момент клика; кэш земли на диске."""
from __future__ import annotations

import time

import pygame
import pytest

from game.assets.sprite_lib import ensure_srcalpha
from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.game.arena import ARENA_RADIUS, ArenaWorld
from game.game.battle import draw_mini_flag
from game.video_player import VideoOverlay
from tests.helpers import capture_draw_calls, capture_rendered_texts


def test_tiktok_minus_half_only_pops_on_click(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.tiktok = VideoOverlay(app, "14", mode="tiktok")
    v = b.tiktok
    assert v._reaction_floaters == []
    # Без клика постоянный ярлычок НЕ рисуется:
    with capture_rendered_texts() as seen:
        v.draw(app.canvas)
    assert "-0.5с" not in seen
    # Клик по реакции: всплывающий текст появляется, счётчик растёт:
    name, rect = v._reaction_rects(1280, 720)[1]
    app.input.mouse_pos = rect.center
    app.input.pressed_mouse.add(1)
    v.update(0.016, app.input)
    app.input.pressed_mouse.discard(1)
    assert v.reaction_counts[name] == 1 and v.reaction_skip_bonus == pytest.approx(0.5)
    assert len(v._reaction_floaters) == 1
    # Счётчик вернулся на прежнее место (строго по вертикальному центру кнопки):
    with capture_draw_calls() as calls:
        v.draw(app.canvas)
    assert any(str(t) == "1" and tuple(p) == (rect.right + 12, rect.centery) for t, p in calls)
    # Через ~0.9с всплывающий текст сам гаснет:
    v.update(1.0, app.input)
    assert v._reaction_floaters == []


def test_bushes_are_procedural_variants(app):
    surfs = app.assets.bush_surfs
    assert len(surfs) >= 3
    for s in surfs:
        assert s.get_flags() & pygame.SRCALPHA
        assert s.get_width() >= 70 and s.get_height() >= 48     # не старый квадратный тайл 46×40
        assert s.get_at((0, 0)).a == 0 and s.get_at((s.get_width() - 1, 0)).a == 0  # прозрачные углы
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    kinds = {id(p.surf) for p in b.arena.props if p.kind == "bush"}
    assert len(kinds) >= 2, "на арене должны быть разные виды кустов, а не один тайл"


def test_barrel_explosion_hurts_player_only_when_close(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 0.0
    b.shield_hp = 0.0
    b.shield_timer = 0.0
    b.cheat_god = False
    pr = b.arena.barrels_list[0]
    pr.x, pr.y = 0.0, 0.0
    b.boss_pos = pygame.Vector2(900.0, 900.0)
    # Далеко от бочки: взрыва достаточно, игрок не страдает и не станится/не подлетает:
    b.player_pos = pygame.Vector2(500.0, 0.0)
    b.player_hp = b.max_player_hp
    b._damage_prop(pr, 9999.0)
    assert not pr.alive
    assert b.player_hp == pytest.approx(b.max_player_hp)
    assert b.ejected is False
    # Вплотную: та же бочка бьёт игрока — игрок станится и подлетает:
    pr.alive, pr.hp = True, 24.0
    b.player_pos = pygame.Vector2(60.0, 0.0)
    b.invuln_timer = 0.0
    b._damage_prop(pr, 9999.0)
    assert b.player_hp < b.max_player_hp
    assert b.ejected is True
    assert b.eject_t == 0.0
    assert b.eject_vel.x > 0.0  # отлетает вправо от бочки в (0,0)


def test_barrel_explosion_player_stun_launch_and_recovery(app):
    """При получении урона от взрыва бочки игрок станится, подлетает (как на питбайке в Дне 2,

    но без фраз) и через 0.85 с управление возвращается."""
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 0.0
    b.shield_hp = 0.0
    b.shield_timer = 0.0
    b.cheat_god = False
    pr = b.arena.barrels_list[0]
    pr.x, pr.y = 100.0, 100.0
    b.player_pos = pygame.Vector2(100.0, 150.0)  # южнее бочки
    b._damage_prop(pr, 9999.0)
    assert b.ejected is True
    assert b.eject_vel.y > 0.0  # отлетает на юг
    assert getattr(b, "crash_phrase", "") == ""  # без текстовых фраз

    # Во время стана/вылета действия заблокированы:
    assert b.try_shoot_mana() is False
    assert b.do_dash() is False
    assert b.do_slash() is False
    assert b.do_parry() is False
    assert b.do_shield() is False
    assert b.try_blink() is False

    # Отрисовка в воздухе с вращением и тенью не падает:
    app.draw()

    # Физика вылета: обновляем кадры
    initial_y = b.player_pos.y
    for _ in range(30):  # ~0.5 с
        b._update_player(1.0 / 60.0, app.input)
    assert b.ejected is True
    assert b.player_pos.y > initial_y
    assert b.eject_spin > 0.0

    # Завершение вылета (0.85 с):
    for _ in range(30):  # ещё 0.5 с -> суммарно 1.0 с
        b._update_player(1.0 / 60.0, app.input)
    assert b.ejected is False

    # Управление вернулось:
    assert b.do_shield() is True


def test_barrel_explosion_invulnerable_or_shielded_does_not_eject(app):
    """Если игрок не получил урон (например, неуязвим), он не станится и не подлетает."""
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    pr = b.arena.barrels_list[0]
    pr.x, pr.y = 0.0, 0.0
    b.player_pos = pygame.Vector2(50.0, 0.0)
    b.invuln_timer = 2.0  # неуязвим
    hp_before = b.player_hp
    b._damage_prop(pr, 9999.0)
    assert b.player_hp == hp_before
    assert b.ejected is False


def test_roulette_hover_glass_and_sin_card(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    ov = b.start_roulette(by_player=True)
    assert ov is not None and b.roulette is ov
    # Курсор над вторым бокалом:
    app.input.mouse_pos = (ov._card_centers[1], ov._card_top + 60)
    ov.draw(app.canvas)
    assert ov._hovered_glass == 1
    # Экран «ТРЮКИ» открыт — курсор над первой картой греха (Гордыня):
    assert ov.open_tricks() is True
    r0 = ov._sin_rects[0][0]
    app.input.mouse_pos = r0.center
    ov.draw(app.canvas)
    assert ov._hovered_sin is not None and ov._hovered_sin["id"] == ov._sin_rects[0][1]["id"]
    # Курсор нигде: hover сброшен:
    app.input.mouse_pos = (5, 5)
    ov.draw(app.canvas)
    assert ov._hovered_glass is None and ov._hovered_sin is None


def test_israel_flag_is_real(app):
    f = app.assets.flag_surf
    assert f is not None and (f.get_flags() & pygame.SRCALPHA)
    w, h = f.get_size()
    # Углы белого полотнища (не чёрные и не прозрачные):
    for p in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
        c = f.get_at(p)
        assert c.r > 235 and c.g > 235 and c.b > 235, (p, c)
    # Синяя полоса сверху и белая середина между полосами:
    stripe = f.get_at((w // 2, int(h * 0.20)))
    assert stripe.b > stripe.r + 60, stripe
    mid = f.get_at((4, h // 2))
    assert mid.r > 235 and mid.b > 200, mid
    # Звезда Давида: синих пикселей в центральном квадрате должно быть много (это не «плюс»):
    blues = 0
    for x in range(w // 2 - 22, w // 2 + 22):
        for y in range(h // 2 - 22, h // 2 + 22):
            c = f.get_at((x, y))
            if c.b > c.r + 60:
                blues += 1
    assert blues > 60, f"звезды почти нет: синих пикселей {blues}"
    # Мини-версия (fallback-рисовальщик) тоже с настоящей звездой:
    s = pygame.Surface((44, 32), pygame.SRCALPHA)
    draw_mini_flag(s, pygame.Rect(0, 0, 44, 32))
    blues2 = sum(1 for x in range(14, 30) for y in range(8, 24)
                 if (lambda c: c.b > c.r + 50)(s.get_at((x, y))))
    assert blues2 > 12


def test_ensure_srcalpha_and_no_black_box_around_player(app):
    # Хелпер: непрозрачную поверхность пересоздаёт с альфой, с альфой — не трогает:
    opaque = pygame.Surface((10, 10))
    opaque.fill((200, 50, 50))
    fixed = ensure_srcalpha(opaque)
    assert fixed is not opaque and (fixed.get_flags() & pygame.SRCALPHA)
    assert fixed.get_at((5, 5))[:3] == (200, 50, 50)
    alpha_surf = pygame.Surface((10, 10), pygame.SRCALPHA)
    assert ensure_srcalpha(alpha_surf) is alpha_surf

    # Интегрально: пьяный режим (поворот спрайта + призрачный след) и фембой —
    # углы прямоугольника игрока обязаны показывать траву, а не чёрный фон:
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.player_drunk = 70.0                      # sobriety=30: качание <=90 и призраки <=40
    b.femboy_timer = 5.0
    b._ghost_trail = [(b.player_pos.copy() + pygame.Vector2(-30, 0), "down", b.time - 0.1),
                      (b.player_pos.copy() + pygame.Vector2(25, 5), "left", b.time - 0.05)]
    app.draw()
    r = b._last_player_rect
    assert r is not None
    corners = [app.canvas.get_at((r.x + 3, r.y + 3)), app.canvas.get_at((r.right - 4, r.y + 3)),
               app.canvas.get_at((r.x + 3, r.bottom - 4)), app.canvas.get_at((r.right - 4, r.bottom - 4))]
    black = [c for c in corners if c.r < 25 and c.g < 25 and c.b < 25]
    assert len(black) <= 1, f"углы игрока чёрные (фон вместо прозрачности): {corners}"


def test_ground_disk_cache_roundtrip(app):
    from game.core.config import get_data_dir
    from game.game.arena import GROUND_CACHE_NAME
    p = get_data_dir() / GROUND_CACHE_NAME
    w1 = ArenaWorld(app.assets)
    assert w1.ground_cache.get_size() == (ARENA_RADIUS * 2, ARENA_RADIUS * 2)
    # Фоновый поток дописывает PNG — подождём файл (атомарный rename после полной записи):
    deadline = time.time() + 10.0
    while time.time() < deadline and not p.exists():
        time.sleep(0.05)
    assert p.exists(), "кэш земли не сохранился на диск"
    # Проверяем, что это настоящий PNG (а не TGA из-за `.png.tmp`!) и повторная загрузка не перепекает землю:
    assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", "кэш земли должен быть настоящим PNG"
    bake_called = []
    orig_bake = ArenaWorld._bake_ground
    ArenaWorld._bake_ground = lambda self: (bake_called.append(1) or orig_bake(self))
    try:
        w2 = ArenaWorld(app.assets)
    finally:
        ArenaWorld._bake_ground = orig_bake
    assert not bake_called, "кэш земли не загрузился с диска и был перепечён заново"
    assert w2.ground_cache.get_size() == (ARENA_RADIUS * 2, ARENA_RADIUS * 2)
