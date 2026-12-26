# -*- coding: utf-8 -*-
"""Зона сдачи в настоящем бою: подтверждение «Вы уверены, что хотите сдаться?».

Раньше выход из арены через южный проём сразу выбрасывал из боя — одно неверное
движение, и бой потерян. Теперь появляется окошко:

  * «Да»  — открывается экран смерти, но с бейджем «СДАЛСЯ» (не «ПОРАЖЕНИЕ»),
            счётчик смертей не растёт, звук удара и VHS-фазы не играют;
  * «Нет» — игрока телепортирует вперёд от зоны сдачи, и случайно вызвать её
            второй раз уже нельзя.
"""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA
from game.game.death_timing import DISAPPOINTED_AT
from tests.helpers import capture_rendered_texts, hold_scancode, press_key, release_scancode, step


def _battle(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    app.scene = b
    return b


def _enter_surrender_zone(b) -> None:
    b.player_pos.update(0.0, b.SURRENDER_Y + 20.0)


def _buttons_texts(b):
    return [btn.text for btn in b._surrender_buttons]


# ---------------------------------------------------------------------------
# Вход в зону — вопрос, а не выход из боя
# ---------------------------------------------------------------------------
def test_surrender_zone_asks_instead_of_leaving_the_battle(app):
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)

    assert b.state == "fight", "выход из арены не должен сразу заканчивать бой"
    assert b.surrender_ask is True, "должно появиться подтверждение сдачи"
    assert app.scene is b, "игрока не должно выбрасывать из боя без подтверждения"
    assert sorted(_buttons_texts(b)) == sorted(["Да, сдаться", "Нет, продолжаю бой"])
    assert app.music.paused, "на время вопроса бой и музыка стоят"


def test_question_window_draws_with_the_expected_text(app):
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)
    with capture_rendered_texts() as seen:
        app.draw(app.canvas)
    joined = " | ".join(seen)
    assert "Вы уверены, что хотите сдаться?" in joined, f"нет текста вопроса: {joined}"
    assert "Да, сдаться" in joined and "Нет, продолжаю бой" in joined


def test_world_is_frozen_while_the_question_is_open(app):
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)
    assert b.surrender_ask
    start_pos = pygame.Vector2(b.player_pos)
    boss_hp = b.boss_hp
    hold_scancode(app, pygame.KSCAN_A)      # пытаемся уйти влево
    step(app, 20)
    release_scancode(app, pygame.KSCAN_A)
    assert pygame.Vector2(b.player_pos) == start_pos, "пока открыт вопрос, димас не двигается"
    assert b.boss_hp == boss_hp, "пока открыт вопрос, бой не идёт"


# ---------------------------------------------------------------------------
# «Да» → экран смерти со «СДАЛСЯ»
# ---------------------------------------------------------------------------
def test_yes_opens_death_screen_with_surrendered_badge(app):
    b = _battle(app)
    deaths_before = int(app.profile.stat("deaths"))
    _enter_surrender_zone(b)
    step(app, 2)
    b._surrender_buttons[0].callback()       # кнопка «Да, сдаться»
    assert b.state == "dead"
    assert b._death_surrendered is True
    assert b.death_t >= DISAPPOINTED_AT, "после сдачи экран смерти показывается сразу, без «полежал на траве»"
    assert b._death_snapshot["surrendered"] is True
    assert b._death_snapshot["cause_label"] == "Сдался"

    with capture_rendered_texts() as seen:
        step(app, 30)
    joined = " | ".join(seen)
    assert "СДАЛСЯ" in joined, f"на экране смерти нет бейджа «СДАЛСЯ»: {joined}"
    assert "ПОРАЖЕНИЕ" not in joined, "сдача не должна подписываться как поражение"
    assert int(app.profile.stat("deaths")) == deaths_before, "сдача не считается смертью"


def test_confirm_by_key_y(app):
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)
    assert b.surrender_ask
    press_key(app, pygame.KSCAN_Y)
    assert b.state == "dead" and b._death_surrendered is True


def test_surrendered_death_screen_has_the_same_buttons(app):
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)
    b.confirm_surrender()
    ids = [btn.id for btn in b._death_buttons]
    assert ids == ["death_retry", "death_menu"], "после сдачи должны остаться «Попробовать ещё раз» и выход"


# ---------------------------------------------------------------------------
# «Нет» → телепорт от зоны сдачи
# ---------------------------------------------------------------------------
def test_no_teleports_the_player_away_from_the_zone(app):
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)
    b._surrender_buttons[1].callback()       # кнопка «Нет, продолжаю бой»

    assert b.surrender_ask is False
    assert b.state == "fight", "после «Нет» бой продолжается"
    assert b.player_pos.y <= b.SURRENDER_Y - b.SURRENDER_BACKSTEP + 1e-6, "игрока не отодвинули от зоны сдачи"
    assert abs(b.player_pos.x) <= b.SOUTH_GAP_HALF_W, "игрока нельзя телепортировать в стену арены"

    # Стоим на новом месте — сдача не срабатывает заново:
    for _ in range(60):
        step(app, 1)
        assert b.surrender_ask is False, "сдача вызвалась повторно без повторного входа в зону"
    assert b.state == "fight"


def test_cancel_by_esc_and_n(app):
    for key in (pygame.KSCAN_ESCAPE, pygame.KSCAN_N):
        b = _battle(app)
        _enter_surrender_zone(b)
        step(app, 2)
        assert b.surrender_ask
        press_key(app, key)
        assert b.surrender_ask is False, f"клавиша {key} не отменила сдачу"
        assert b.state == "fight"
        assert app.scene is b


def test_zone_can_be_entered_again_after_cancel(app):
    """После «Нет» игрок может снова дойти до зоны — вопрос появится опять."""
    b = _battle(app)
    _enter_surrender_zone(b)
    step(app, 2)
    b.cancel_surrender()
    _enter_surrender_zone(b)
    step(app, 2)
    assert b.surrender_ask is True


def test_there_is_no_lock_after_cancel(app):
    """Никакого лока нет: защита от повторного срабатывания — только сам телепорт."""
    b = _battle(app)
    assert not hasattr(b, "_surrender_lock_t")
    assert not hasattr(b, "SURRENDER_LOCK_T")
    _enter_surrender_zone(b)
    step(app, 2)
    b.cancel_surrender()
    # Телепорт увёл из зоны — и сразу же можно идти назад и снова получить вопрос:
    assert abs(b.player_pos.x) <= b.SOUTH_GAP_HALF_W
    assert b.player_pos.y < b.SURRENDER_Y
    step(app, 6)
    _enter_surrender_zone(b)
    step(app, 2)
    assert b.surrender_ask is True


# ---------------------------------------------------------------------------
# Красный полупрозрачный хитбокс зоны сдачи
# ---------------------------------------------------------------------------
def test_surrender_zone_rect_matches_the_trigger_area(app):
    b = _battle(app)
    r = b._surrender_zone_rect()
    # По x — ровно та область, где сдача реально срабатывает (|x| <= 190 + 60):
    assert r.left == -int(b.SOUTH_GAP_HALF_W + b.ZONE_HINT_MARGIN) == -250
    assert r.right == 250
    # По y — начинается там же, где срабатывает подтверждение:
    assert r.top == int(b.SURRENDER_Y)


def test_zone_hitbox_appears_near_and_disappears_when_far(app):
    b = _battle(app)
    b.player_pos.update(0.0, 175.0)         # далеко в арене
    step(app, 10)
    assert b._zone_hint_t == 0.0, "хитбокс не должен висеть, когда игрок далеко"

    b.player_pos.update(0.0, b.SURRENDER_Y - 120.0)   # подошли к зоне
    step(app, 20)
    assert b._zone_hint_t > 0.9, f"рядом с зоной хитбокс должен проявиться: {b._zone_hint_t:.2f}"

    b.player_pos.update(0.0, 175.0)         # отошли
    step(app, 30)
    assert b._zone_hint_t == 0.0, f"после ухода хитбокс должен исчезнуть: {b._zone_hint_t:.2f}"


def test_zone_hitbox_is_red_and_translucent_on_screen(app):
    b = _battle(app)
    b.player_pos.update(0.0, b.SURRENDER_Y - 120.0)
    step(app, 25)
    assert b._zone_hint_t > 0.9
    app.draw(app.canvas)
    r = b._surrender_zone_rect()
    x0, y0 = b.camera.world_to_screen_xy(r.left, r.top)
    x1, y1 = b.camera.world_to_screen_xy(r.right, r.bottom)
    w, h = app.canvas.get_size()
    sx = max(2, min(w - 3, (x0 + x1) // 2))
    sy = max(2, min(h - 3, (y0 + y1) // 2))
    col = app.canvas.get_at((sx, sy))[:3]
    assert col[0] > col[1] and col[0] > col[2], f"зона должна быть красной, а пиксель {col}"


# ---------------------------------------------------------------------------
# Обычная смерть не сломалась
# ---------------------------------------------------------------------------
def test_normal_death_still_shows_porazhenie(app):
    b = _battle(app)
    b._enter_death()
    assert b._death_surrendered is False
    assert b._death_snapshot["surrendered"] is False
    assert b._death_snapshot["deaths_total"] >= 1

    with capture_rendered_texts() as seen:
        b.death_t = DISAPPOINTED_AT + 0.1
        step(app, 10)
    joined = " | ".join(seen)
    assert "ПОРАЖЕНИЕ" in joined, "обычная смерть должна остаться «ПОРАЖЕНИЕМ»"
    assert "СДАЛСЯ" not in joined


def test_cursor_becomes_menu_arrow_over_the_question(app):
    """Над окошком сдачи курсор — стрелка (а не прицел), чтобы попасть по кнопкам."""
    b = _battle(app)
    step(app, 1)
    assert app.cursor_ctrl.mode == "battle"
    _enter_surrender_zone(b)
    step(app, 2)
    assert b.surrender_ask
    assert app.cursor_ctrl.mode == "menu", "над кнопками «Да/Нет» нужен обычный курсор"
    b.cancel_surrender()
    step(app, 1)
    assert app.cursor_ctrl.mode == "battle", "после «Нет» возвращается прицел боя"
