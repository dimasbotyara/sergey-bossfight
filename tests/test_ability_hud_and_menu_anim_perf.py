# -*- coding: utf-8 -*-
"""Регрессы: вертикальная панель способностей и производительность анимации открытия меню."""
from __future__ import annotations

import time

import pygame

from game.core.config import MODE_ANYA
from game.core.utils import apply_alpha_safe, fade_alpha_inplace
from game.game import battle as B
from game.ui.modal_anim import draw_animated_panel
from game.ui.pause_menu import draw_pause_overlay, make_pause_buttons
from tests.helpers import capture_draw_calls, capture_rendered_texts


def _battle(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.state = "fight"
    b.boss_attack_cd = 999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    return b


def test_ability_panel_is_compact_vertical_list_with_icons(app):
    b = _battle(app)
    with capture_draw_calls() as calls:
        b.draw(app.canvas)

    texts = {t: pos for t, pos in calls}
    # Строки атаки «Мана» больше нет в списке навыков, а ульта подписана просто «Фембой».
    assert "Мана" not in texts
    assert "ФЕМБОЙ (F)" not in texts
    assert "Фембой" in texts

    names = ["Рывок", "Дуга", "Парир", "Щит", "Блинк", "Фембой"]
    ys = [texts[n][1] for n in names]
    assert ys == sorted(ys) and len(set(ys)) == len(names), "способности идут сверху вниз по списку"
    # Шрифт подписей увеличен: 14 px (раньше было 11).
    assert b.app.fonts.current(14, bold=True).size("Фембой")[1] > b.app.fonts.current(11).size("Фембой")[1]

    r = b.ability_panel_rect
    assert r.width <= 220 and r.height <= 210
    assert r.w * r.h < 310 * 142, "панель занимает меньше места, чем прежняя сетка 3×2"

    # Для каждой строки рисуется иконка способности (и иконка F для ульты).
    icons = []
    orig = B._ability_icon

    def spy(tile_id, size):
        icons.append((tile_id, size))
        return orig(tile_id, size)

    B._ability_icon = spy
    try:
        b.draw(app.canvas)
    finally:
        B._ability_icon = orig
    assert len(icons) == 6
    assert all(size == 20 for _, size in icons)
    assert icons[-1][0] == 770


def test_cooldown_progressbars_appear_only_while_recharging(app, monkeypatch):
    b = _battle(app)
    bars = []
    monkeypatch.setattr(B, "_draw_pixel_cd_bar",
                        lambda surf, rect, frac, color: bars.append((rect.copy(), frac)))

    b.draw(app.canvas)
    assert bars == [], "готовые способности не рисуют полосы перезарядки"

    b.dash_cd = 0.8
    b.ult_cd = 18.0
    with capture_rendered_texts() as texts:
        b.draw(app.canvas)
    assert len(bars) == 2
    assert all(0.0 < frac < 1.0 for _, frac in bars)
    assert bars[0][0].y < bars[1][0].y
    assert "0.8с" in texts
    assert "18с" in texts


def test_fade_alpha_inplace_matches_safe_variant():
    base = pygame.Surface((48, 32), pygame.SRCALPHA)
    base.fill((70, 120, 200, 255))
    pygame.draw.rect(base, (255, 40, 90, 140), (4, 4, 20, 12))
    a = apply_alpha_safe(base, 137)
    b = fade_alpha_inplace(base.copy(), 137)
    assert pygame.image.tobytes(a, "RGBA") == pygame.image.tobytes(b, "RGBA")


def test_menu_open_animation_cost_stays_close_to_steady_state(app):
    """Анимация модалки не должна просаживать FPS относительно обычного кадра меню."""
    surf = app.canvas
    buttons = make_pause_buttons([lambda: None] * 4, ["Продолжить", "Заново", "Настройки", "Меню"],
                                 ["p0", "p1", "p2", "p3"])

    class _Vol:
        def draw(self, s):
            pass

    def measure(anim_t):
        t0 = time.perf_counter()
        for _ in range(25):
            draw_pause_overlay(surf, app, buttons, _Vol(), title="ПАУЗА В БОЮ",
                               footnote="Во время паузы часы музыки и босса стоят.",
                               anim_t=anim_t, anim_dur=0.28)
        return (time.perf_counter() - t0) / 25

    steady = measure(0.30)
    anim = measure(0.10)
    assert anim < steady * 3.0 + 0.002, f"анимация открытия слишком тяжёлая: {anim:.4f} vs {steady:.4f} с"


def test_animated_panel_reuses_snapshot_without_mixing_content(app):
    surf = app.canvas
    calls = []

    def draw_content(dst):
        calls.append(True)
        pygame.draw.rect(dst, (60, 90, 140), (400, 200, 200, 100))

    rect = pygame.Rect(400, 200, 200, 100)
    draw_animated_panel(surf, rect, 0.10, 0.28, draw_content, cache_key="one")
    draw_animated_panel(surf, rect, 0.11, 0.28, draw_content, cache_key="one")
    assert len(calls) == 1, "в рамках одного шага анимации панель рисуется из снимка"

    other_calls = []

    def draw_other(dst):
        other_calls.append(True)
        pygame.draw.rect(dst, (200, 60, 90), (400, 200, 200, 100))

    draw_animated_panel(surf, rect, 0.11, 0.28, draw_other, cache_key="two")
    assert len(other_calls) == 1, "другая панель не берёт чужой снимок из кэша"
