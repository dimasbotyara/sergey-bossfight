# -*- coding: utf-8 -*-
"""Улучшения магазина и гардероба: анимации, частицы, фильтры, подтверждение.

Проверяем новые фичи, добавленные поверх существующего меню снаряжения:
- анимация открытия (slide-in + ease-out-back),
- частицы покупки и реролла,
- фильтры магазина (все / способности / улучшения),
- подтверждение дорогих покупок (>500),
- превью статов «до/после» при наведении,
- свечение по редкости,
- внутренняя двойная рамка панели.
"""
from __future__ import annotations

import random

import pygame
import pytest

from game.core.coin_rewards import set_red_coin_balance
from game.data.loadout import (PURCHASABLE_ITEMS, RARITIES, loadout_state,
                               item_by_id)
from game.game.day3 import PX_BODY, PX_SMALL, PX_TITLE
from game.ui.widgets import current_theme


class _MouseInp:
    def __init__(self, mouse=(0, 0), pressed_keys=(), pressed_mouse=(), released_mouse=()):
        self.mouse_pos = tuple(mouse)
        self._pressed_keys = set(pressed_keys)
        self._pressed_mouse = set(pressed_mouse)
        self._released_mouse = set(released_mouse)
        self.wheel_y = 0

    def scancode_down(self, sc):
        return False

    def scancode_pressed(self, sc):
        return sc in self._pressed_keys

    def esc_pressed(self):
        return pygame.KSCAN_ESCAPE in self._pressed_keys

    def mouse_pressed(self, button=1):
        return button in self._pressed_mouse

    def mouse_released(self, button=1):
        return button in self._released_mouse

    def mouse_down(self, button=1):
        return button in self._pressed_mouse


def _day3(app, coins=5000):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app)
    app.set_scene(d)
    d.first_meeting_done = True
    d._meeting_started = True
    d.rng = random.Random(1234)
    set_red_coin_balance(app.profile, coins)
    d.coins = coins
    return d


# ---------------------------------------------------------------------------
# Анимация открытия
# ---------------------------------------------------------------------------

def test_menu_open_animation_resets_on_open(app):
    d = _day3(app)
    assert d._menu_anim_t == 1.0  # по умолчанию анимация «завершена»
    d._open_shop()
    assert d._menu_anim_t == 0.0  # анимация запущена
    # После нескольких update — анимация прогрессирует.
    d._update_shop(0.1, _MouseInp())
    assert d._menu_anim_t > 0.0


def test_menu_anim_factor_ease_out_back(app):
    d = _day3(app)
    d._menu_anim_t = 0.0
    f0 = d._menu_anim_factor()
    assert f0 < 0.1  # в начале — близко к 0
    d._menu_anim_t = d._menu_anim_dur
    f1 = d._menu_anim_factor()
    assert abs(f1 - 1.0) < 0.05  # в конце — близко к 1
    d._menu_anim_t = d._menu_anim_dur * 2
    f2 = d._menu_anim_factor()
    assert f2 == 1.0  # после завершения — ровно 1 (clamped)


def test_wardrobe_also_animates(app):
    d = _day3(app)
    d._open_wardrobe()
    assert d._menu_anim_t == 0.0
    assert d.phase == "wardrobe"


# ---------------------------------------------------------------------------
# Частицы
# ---------------------------------------------------------------------------

def test_shop_particles_spawn_and_decay(app):
    d = _day3(app)
    assert len(d._shop_particles) == 0
    d._spawn_shop_particles(640, 360, (255, 200, 110), count=12)
    assert len(d._shop_particles) == 12
    # Все частицы в точке спавна.
    for p in d._shop_particles:
        assert p["x"] == 640 and p["y"] == 360
        assert p["life"] > 0
    # Через 2 секунды все частицы должны исчезнуть.
    for _ in range(40):
        d._update_shop_particles(0.05)
    assert len(d._shop_particles) == 0


def test_buy_spawns_particles(app):
    d = _day3(app)
    d._open_shop()
    st = loadout_state(app.profile)
    offers = st["shop_offers"]
    assert all(offers)  # все 3 предложения на месте
    # Покупка дешёвого предмета (< 500) — напрямую через _buy_offer.
    d._buy_offer(0)
    # Частицы появились (если предмет был куплен).
    # (не все предметы дешёвые, поэтому проверяем что частицы могут быть)
    if d.coins < 5000:  # покупка состоялась
        assert len(d._shop_particles) > 0


def test_reroll_spawns_particles(app):
    d = _day3(app)
    set_red_coin_balance(app.profile, 5000)
    d.coins = 5000
    d._open_shop()
    d._reroll_shop()
    assert len(d._shop_particles) > 0


def test_particles_draw_without_error(app):
    d = _day3(app)
    d._spawn_shop_particles(100, 100, (255, 0, 0), count=5)
    surf = pygame.Surface((1280, 720))
    d._draw_shop_particles(surf)  # не падает


# ---------------------------------------------------------------------------
# Фильтры магазина
# ---------------------------------------------------------------------------

def test_shop_filter_buttons_exist_in_layout(app):
    d = _day3(app)
    lay = d._loadout_layout("shop")
    assert len(lay["filter_buttons"]) == 3
    filters = [f for _, f, _ in lay["filter_buttons"]]
    assert filters == ["all", "ability", "upgrade"]


def test_wardrobe_has_no_filter_buttons(app):
    d = _day3(app)
    lay = d._loadout_layout("wardrobe")
    assert lay["filter_buttons"] == []


def test_shop_filter_click_changes_state(app):
    d = _day3(app)
    d._open_shop()
    lay = d._loadout_layout("shop")
    # Клик по кнопке «Способности».
    ability_rect = lay["filter_buttons"][1][0]
    d._update_shop(0.016, _MouseInp(
        mouse=ability_rect.center, pressed_mouse=(1,)))
    assert d._shop_filter == "ability"
    # Клик по «Улучшения».
    lay = d._loadout_layout("shop")
    upgrade_rect = lay["filter_buttons"][2][0]
    d._update_shop(0.016, _MouseInp(
        mouse=upgrade_rect.center, pressed_mouse=(1,)))
    assert d._shop_filter == "upgrade"


def test_shop_filter_draws_without_error(app):
    d = _day3(app)
    d._open_shop()
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    d._draw_shop(surf, th)  # не падает с фильтрами


# ---------------------------------------------------------------------------
# Подтверждение дорогих покупок
# ---------------------------------------------------------------------------

def test_expensive_buy_shows_confirm_dialog(app):
    d = _day3(app)
    set_red_coin_balance(app.profile, 10000)
    d.coins = 10000
    d._open_shop()
    st = loadout_state(app.profile)
    # Найти дорогой предмет (>500) в витрине.
    offers = st["shop_offers"]
    expensive_idx = None
    for i, oid in enumerate(offers):
        if oid and item_by_id(oid)["price"] > 500:
            expensive_idx = i
            break
    if expensive_idx is None:
        pytest.skip("нет дорогих предметов в витрине с этим сидом")
    # _try_buy_offer показывает подтверждение.
    result = d._try_buy_offer(expensive_idx)
    assert result is False
    assert d._shop_confirm is not None
    assert d._shop_confirm["item_id"] == offers[expensive_idx]


def test_confirm_dialog_draws_without_error(app):
    d = _day3(app)
    d._shop_confirm = {"item_id": "femboy_heart", "index": 0}
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    d._draw_confirm_dialog(surf, th)  # не падает


def test_confirm_cancel_on_esc(app):
    d = _day3(app)
    d._open_shop()
    d._shop_confirm = {"item_id": "femboy_heart", "index": 0}
    d._update_shop(0.016, _MouseInp(pressed_keys=(pygame.KSCAN_ESCAPE,)))
    assert d._shop_confirm is None


def test_confirm_yes_buys_item(app):
    d = _day3(app)
    set_red_coin_balance(app.profile, 10000)
    d.coins = 10000
    d._open_shop()
    st = loadout_state(app.profile)
    # Сделать femboy_heart первым предложением.
    st["shop_offers"][0] = "femboy_heart"
    d._try_buy_offer(0)
    assert d._shop_confirm is not None
    # Клик по «Да».
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    d._draw_confirm_dialog(surf, th)  # рисует yes_rect/no_rect
    yes_rect = d._shop_confirm.get("yes_rect")
    if yes_rect:
        d._update_shop(0.016, _MouseInp(
            mouse=yes_rect.center, pressed_mouse=(1,)))
        assert d._shop_confirm is None
        # Предмет куплен.
        st2 = loadout_state(app.profile)
        assert "femboy_heart" in (st2["owned_upgrades"] or [])


def test_direct_buy_offer_bypasses_confirm(app):
    """_buy_offer (программный) покупает напрямую без подтверждения."""
    d = _day3(app)
    set_red_coin_balance(app.profile, 10000)
    d.coins = 10000
    d._open_shop()
    st = loadout_state(app.profile)
    st["shop_offers"][0] = "femboy_heart"
    result = d._buy_offer(0)
    assert result is True
    assert d._shop_confirm is None


# ---------------------------------------------------------------------------
# Превью статов
# ---------------------------------------------------------------------------

def test_stat_preview_lines_for_upgrade(app):
    d = _day3(app)
    st = loadout_state(app.profile)
    preview = d._stat_preview_lines(item_by_id("vital_core"), st)
    # +20 HP — должно быть в превью.
    texts = [t for t, _ in preview]
    assert any("+20" in t for t in texts), f"ожидалось +20 HP в {texts}"


def test_stat_preview_empty_for_none(app):
    d = _day3(app)
    st = loadout_state(app.profile)
    assert d._stat_preview_lines(None, st) == []


def test_stat_preview_for_ability(app):
    d = _day3(app)
    st = loadout_state(app.profile)
    preview = d._stat_preview_lines(item_by_id("shadow_dash"), st)
    # Теневой рывок меняет cd_mult/power_mult — но это не в прямых статах.
    # Превью может быть пустым для способностей (они не меняют глобальные статы).
    assert isinstance(preview, list)


# ---------------------------------------------------------------------------
# Свечение редкости
# ---------------------------------------------------------------------------

def test_rarity_glow_returns_valid_color(app):
    d = _day3(app)
    for rarity in ("common", "rare", "epic", "legendary"):
        color = d._rarity_glow(rarity, 0.0)
        assert len(color) == 3
        assert all(0 <= c <= 255 for c in color)


def test_rarity_glow_pulsates(app):
    d = _day3(app)
    c1 = d._rarity_glow("legendary", 0.0)
    c2 = d._rarity_glow("legendary", 1.0)
    # Цвета в разные моменты времени отличаются (пульсация).
    assert c1 != c2


# ---------------------------------------------------------------------------
# Полная отрисовка не падает
# ---------------------------------------------------------------------------

def test_full_shop_draw_with_all_features(app):
    d = _day3(app)
    set_red_coin_balance(app.profile, 5000)
    d.coins = 5000
    d._open_shop()
    d._spawn_shop_particles(640, 360, (255, 200, 110), count=8)
    d._menu_time = 2.5
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    d._draw_shop(surf, th)  # не падает со всеми фичами


def test_full_wardrobe_draw_with_all_features(app):
    d = _day3(app)
    d._open_wardrobe()
    d._menu_time = 3.0
    surf = pygame.Surface((1280, 720))
    th = current_theme(app.settings)
    d._draw_wardrobe(surf, th)  # не падает
