# -*- coding: utf-8 -*-
"""Реплики-облачка Алексея Навального и цены магазина после гринда.

Проверяем банк фраз, запись исходов боя (включая стрик на лёгкой сложности,
победу/поражение с читами и позор на первой сложности), сохранение состояния
в профиле и появление облачка при подходе к лавке.
"""
from __future__ import annotations

import random

import pygame
import pytest

from game.core.navalniy_barks import (NAVALNIY_BARK_LINES, bark_text,
                                      is_returning_player, navalniy_barks_state,
                                      pop_bark, queue_bark, record_battle_outcome,
                                      sanitize_navalniy_barks)
from game.data.loadout import PURCHASABLE_ITEMS, SHOP_REROLL_COST


class _FakeProfile:
    def __init__(self, stats=None):
        self.data = {
            "stats": stats or {},
            "coins": {},
            "story": {},
            "navalniy_barks": sanitize_navalniy_barks(None),
        }
        self.saves = 0

    def save(self):
        self.saves += 1


def test_bark_bank_has_required_phrases_and_many_variants():
    all_lines = [line for lines in NAVALNIY_BARK_LINES.values() for line in lines]
    # Фразы, прямо названные в задании.
    for phrase in (
        "Как дела, чемпион?",
        "Здарова, победитель!",
        "О, ты вернулся!",
        "Добро пожаловать снова!",
        "С возвращением!",
        "Поздравляю с победой!... с читами...",
        "Я это ВИДЕЛ. Тебе не отмыться после такого позора.",
    ):
        assert phrase in all_lines
    # Шаблон подкола за стрик на лёгкой сложности.
    assert any(line.startswith("О, {n} в ряд?") for line in all_lines)
    # «Много разных фраз под разные ситуации».
    assert len(NAVALNIY_BARK_LINES) >= 20
    assert len(all_lines) >= 120


def test_sanitize_barks_handles_corrupt_and_missing_outcome_fields():
    state = sanitize_navalniy_barks({
        "win_streak": "3",
        "pending": ["win", "bogus", 42],
        "last_outcome": {"win": True, "difficulty": "easy"},
        "recent_lines": ["Как дела, чемпион?", 7],
    })
    assert state["win_streak"] == 3
    assert state["pending"] == ["win"]
    assert state["last_outcome"]["difficulty"] == "easy"
    assert state["recent_lines"] == ["Как дела, чемпион?"]


def test_returning_player_detection():
    assert not is_returning_player(_FakeProfile())
    assert is_returning_player(_FakeProfile({"battles_started": 1}))
    assert is_returning_player(_FakeProfile({"deaths": 2}))


def test_low_difficulty_win_streak_queues_taunt():
    profile = _FakeProfile()
    record_battle_outcome(profile, win=True, cheats_used=False, difficulty="story")
    first = pop_bark(profile, rng=random.Random(1))
    assert first is not None and first[0] == "win_first"

    situations = record_battle_outcome(
        profile, win=True, cheats_used=False, difficulty="easy")
    assert "low_streak" in situations
    popped = pop_bark(profile, rng=random.Random(2))
    assert popped is not None
    situation, text = popped
    assert situation == "low_streak"
    assert "2" in text


def test_cheat_win_and_story_loss_are_prioritized():
    profile = _FakeProfile()
    record_battle_outcome(profile, win=True, cheats_used=True, difficulty="normal")
    popped = pop_bark(profile, rng=random.Random(3))
    assert popped is not None and popped[0] == "win_cheats"

    # Поражение на первой сложности — позор даже с читами.
    situations = record_battle_outcome(
        profile, win=False, cheats_used=True, difficulty="story")
    assert situations[0] == "loss_story"
    popped = pop_bark(profile, rng=random.Random(4))
    assert popped is not None and popped[0] == "loss_story"


def test_welcome_back_beats_generic_approach():
    profile = _FakeProfile({"battles_started": 1})
    assert is_returning_player(profile)
    queue_bark(profile, "approach")
    queue_bark(profile, "welcome_back")
    popped = pop_bark(profile, rng=random.Random(5))
    assert popped is not None and popped[0] == "welcome_back"


def test_bark_text_formats_streak_number():
    text = bark_text("low_streak", {"low_diff_streak": 4, "recent_lines": []},
                     rng=random.Random(6))
    assert "4" in text
    assert "{n}" not in text


def test_grind_prices_are_far_above_old_economy():
    prices = [it["price"] for it in PURCHASABLE_ITEMS]
    assert min(prices) >= 3000
    assert max(prices) >= 60000
    assert SHOP_REROLL_COST == 1000


def _day3(app):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app)
    app.set_scene(d)
    d.first_meeting_done = True
    d._meeting_started = True
    d.rng = random.Random(42)
    return d


def test_navalniy_bubble_appears_on_far_approach(app):
    d = _day3(app)
    d.navalniy_visible = True
    d._shop_music_on = False
    d._nav_pos = None
    home = d._navalniy_home()
    assert home is not None
    queue_bark(app.profile, "win")

    # Игрок в 10 тайлах от лавки: ещё далеко от разговора (радиус 4), но уже
    # в радиусе подхода — облачко должно выстрелить.
    d.px, d.py = home[0] + 10.0, home[1]
    d.phase = "walk"
    d.moving = False
    d._nav_bubble = None
    d._nav_bark_cd = 0.0
    d._nav_approach_armed = False
    d._tick_navalniy_bubble(0.016)

    assert d._nav_bubble is not None
    assert d._nav_bubble["situation"] == "win"
    surf = pygame.Surface((1280, 720))
    d._draw_navalniy_bubble(surf)  # не падает


def test_purchase_bark_appears_after_closing_shop(app):
    from game.core.coin_rewards import set_red_coin_balance
    from game.data.loadout import loadout_state

    d = _day3(app)
    set_red_coin_balance(app.profile, 100000)
    d.coins = 100000
    d._open_shop()
    st = loadout_state(app.profile)
    st["shop_offers"] = ["vital_core", None, None]
    assert d._buy_offer(0) is True
    # Пока панель открыта, реплика ждёт в очереди; после закрытия — облачко.
    assert d._nav_bubble is None
    assert "purchase" in navalniy_barks_state(app.profile)["pending"]
    d._close_shop()
    assert d._nav_bubble is not None
    assert d._nav_bubble["situation"] == "purchase"


def test_expensive_purchase_bark_appears_after_closing_shop(app):
    from game.core.coin_rewards import set_red_coin_balance
    from game.data.loadout import loadout_state

    d = _day3(app)
    set_red_coin_balance(app.profile, 100000)
    d.coins = 100000
    d._open_shop()
    st = loadout_state(app.profile)
    st["shop_offers"] = ["femboy_heart", None, None]
    assert d._buy_offer(0) is True
    d._close_shop()
    assert d._nav_bubble is not None
    assert d._nav_bubble["situation"] == "expensive_purchase"
