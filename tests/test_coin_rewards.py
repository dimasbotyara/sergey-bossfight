# -*- coding: utf-8 -*-
"""Красные монеты: сохранение Дня 3, награда за бой по формуле и анти-абуз.

Проверяем: наземные монеты Дня 3 и покупки в магазине живут в профиле;
бой платит минимум 250 за первые 10% сноса, дальше — по проценту урона
и сложности; победа платит заметно больше смерти; читы и сдача-повтор
платят 0; серия коротких одинаковых смертей помечается как абуз;
разбивка видна на экране смерти, на победе и оверлеем в главном меню.
"""
from __future__ import annotations

import pytest
import pygame

from game.core.coin_rewards import (
    award_battle_coin_reward,
    compute_coin_reward,
    red_coin_balance,
)
from game.core.config import COIN_MIN_REWARD
from game.game.death_timing import DISAPPOINTED_AT
from tests.helpers import capture_rendered_texts


def _reward(**kw):
    kw.setdefault("mode", "anya")
    kw.setdefault("difficulty", "normal")
    kw.setdefault("battle_time", 180.0)
    return compute_coin_reward(**kw)


# ---------------------------------------------------------------------------
# Чистая формула
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("difficulty", ["story", "easy", "normal", "hard", "nightmare"])
def test_first_ten_percent_always_pays_at_least_minimum(difficulty):
    r = _reward(difficulty=difficulty, win=False, pct_dealt=10.0)
    assert r["total"] >= COIN_MIN_REWARD == 250
    assert sum(line["amount"] for line in r["lines"]) == r["total"]


def test_below_ten_percent_pays_nothing_and_counts_empty():
    r = _reward(win=False, pct_dealt=9.9, battle_time=30.0)
    assert r["total"] == 0
    assert r["reason"] == "below_threshold"
    assert r["empty_attempt"] is True


def test_damage_and_difficulty_scale_reward():
    low = _reward(difficulty="normal", win=False, pct_dealt=25.0)["total"]
    high = _reward(difficulty="normal", win=False, pct_dealt=75.0)["total"]
    nightmare = _reward(difficulty="nightmare", win=False, pct_dealt=75.0)["total"]
    assert 0 < low < high < nightmare or (low < high and nightmare > high)


def test_win_pays_much_more_than_intentional_death_at_same_progress():
    death99 = _reward(difficulty="nightmare", win=False, pct_dealt=99.0)["total"]
    win = _reward(difficulty="nightmare", win=True, pct_dealt=100.0)["total"]
    assert win > death99
    assert any("Победа" in line["label"] for line in _reward(
        difficulty="nightmare", win=True, pct_dealt=100.0)["lines"])


def test_repeat_same_progress_pays_only_fraction():
    first = _reward(difficulty="nightmare", win=False, pct_dealt=10.0)["total"]
    repeat_r = _reward(difficulty="nightmare", win=False, pct_dealt=10.0, paid_best_pct=10.0)
    assert repeat_r["total"] == pytest.approx(first * 0.20, abs=2)
    assert repeat_r["total"] < first


def test_new_progress_delta_pays_full_after_repeat_portion():
    r = _reward(difficulty="normal", win=False, pct_dealt=50.0, paid_best_pct=10.0)
    # Полностью: прирост 40% + 20% от уже оплаченных 10%.
    assert r["total"] > 900
    assert r["new_paid_best_pct"] == 50.0
    assert sum(line["amount"] for line in r["lines"]) == r["total"]


def test_cheats_pay_zero_even_on_win():
    r = _reward(difficulty="nightmare", win=True, pct_dealt=100.0, cheats_used=True)
    assert r["total"] == 0 and r["reason"] == "cheats"
    # Одна короткая понятная строка вместо двух дублирующих фраз про читы.
    assert r["lines"] == [{"label": "x0 Читерский бой", "amount": 0}]


def test_surrender_repeat_pays_nothing_but_new_progress_pays():
    first = _reward(win=False, pct_dealt=30.0, surrendered=True)
    assert first["total"] > 0 and first["reason"] == "surrender"
    repeat = _reward(win=False, pct_dealt=30.0, surrendered=True, paid_best_pct=30.0)
    assert repeat["total"] == 0


def test_story_mode_pays_nothing():
    r = _reward(win=True, pct_dealt=100.0, story_mode=True)
    assert r["total"] == 0 and r["reason"] == "story"


# ---------------------------------------------------------------------------
# Применение к профилю + анти-фарм серия + сохранение на диск
# ---------------------------------------------------------------------------

def test_award_applies_balance_paid_best_and_reloads(tmp_path):
    from game.core.save_manager import ProfileData

    path = tmp_path / "profile.json"
    prof = ProfileData(path=path)
    r1 = award_battle_coin_reward(
        prof, mode="anya", difficulty="nightmare", win=False,
        pct_dealt=10.0, battle_time=120.0)
    assert r1["total"] >= COIN_MIN_REWARD
    assert red_coin_balance(prof) == r1["total"]

    reloaded = ProfileData(path=path)
    assert red_coin_balance(reloaded) == r1["total"]
    state = reloaded.data["coins"]
    assert state["paid_best"]["anya|nightmare"] == 10.0
    assert state["last_reward"]["total"] == r1["total"]


def test_short_repeat_deaths_become_detected_abuse(tmp_path):
    from game.core.save_manager import ProfileData

    prof = ProfileData(path=tmp_path / "profile.json")
    kw = dict(mode="anya", difficulty="nightmare", win=False, pct_dealt=10.0, battle_time=25.0)
    first = award_battle_coin_reward(prof, **kw)
    assert first["total"] >= COIN_MIN_REWARD and not first["abuse_detected"]

    second = award_battle_coin_reward(prof, **kw)  # повтор: только 20%
    assert 0 < second["total"] < first["total"]

    third = award_battle_coin_reward(prof, **kw)   # серия коротких смертей: абуз
    assert third["total"] == 0 and third["abuse_detected"] is True
    assert prof.data["coins"]["abuse_attempts"] == 1
    # Удержанная выплата оплаченный прогресс не сжигает.
    assert prof.data["coins"]["paid_best"]["anya|nightmare"] == 10.0

    # Честный долгий бой с ростом прогресса серию сбрасывает и платит снова.
    honest = award_battle_coin_reward(
        prof, mode="anya", difficulty="nightmare", win=False,
        pct_dealt=25.0, battle_time=180.0)
    assert honest["total"] > 0 and honest["farm_streak"] == 0


def test_corrupt_coin_state_is_sanitized(tmp_path):
    from game.core.save_manager import ProfileData

    path = tmp_path / "profile.json"
    path.write_text('{"coins": {"balance": -50, "paid_best": {"x": "bad"}, '
                    '"farm_streak": "no", "day3_collected": [1, "2", -3, true]}}',
                    encoding="utf-8")
    prof = ProfileData(path=path)
    assert red_coin_balance(prof) == 0
    assert prof.data["coins"]["paid_best"] == {}
    assert prof.data["coins"]["day3_collected"] == [1, 2]


# ---------------------------------------------------------------------------
# День 3: монеты сохраняются между сценами и перезагрузкой профиля
# ---------------------------------------------------------------------------

class _FakeInp:
    def __init__(self, pressed=()):
        self._pressed = set(pressed)
        self.mouse_pos = (640, 360)

    def scancode_down(self, sc):
        return False

    def scancode_pressed(self, sc):
        return sc in self._pressed

    def esc_pressed(self):
        return pygame.KSCAN_ESCAPE in self._pressed

    def space_pressed(self):
        return pygame.KSCAN_SPACE in self._pressed

    def enter_pressed(self):
        return pygame.KSCAN_RETURN in self._pressed

    def mouse_pressed(self, button=1):
        return False

    def mouse_pos_xy(self):
        return self.mouse_pos


def _day3(app, **kw):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app, **kw)
    app.set_scene(d)
    return d


def test_day3_ground_coins_and_spending_persist(app):
    from game.core.save_manager import ProfileData

    d = _day3(app)
    coin = d.map["coins"][0]
    value = int(coin.get("value", 5))
    d.px, d.py = coin["x"] + 0.5, coin["y"] + 0.5
    d.update(0.016, _FakeInp())
    assert d.coins == value
    assert red_coin_balance(app.profile) == value

    # Новая сцена Дня 3 (перезаход): монета уже собрана, баланс на месте,
    # повторно с той же клетки не начисляется.
    d2 = _day3(app)
    assert d2.coins == value
    assert 0 in d2.picked_coins
    d2.px, d2.py = coin["x"] + 0.5, coin["y"] + 0.5
    d2.update(0.016, _FakeInp())
    assert d2.coins == value

    # Перезагрузка профиля с диска видит и баланс, и собранную монету.
    reloaded = ProfileData(path=app.profile.path)
    assert red_coin_balance(reloaded) == value
    assert 0 in reloaded.data["coins"]["day3_collected"]

    # Покупка в магазине тоже сразу пишется в профиль. Зелий больше нет:
    # витрина — способности/улучшения за красные монеты (vital_core = 3000).
    from game.core.coin_rewards import set_red_coin_balance
    from game.data.loadout import loadout_state
    set_red_coin_balance(app.profile, 4000)
    d2.coins = 4000
    state = loadout_state(app.profile)
    state["shop_offers"] = ["vital_core", None, None]
    assert d2._buy_offer(0) is True
    assert red_coin_balance(app.profile) == 1000
    assert "vital_core" in loadout_state(app.profile)["owned_upgrades"]
    reloaded = ProfileData(path=app.profile.path)
    assert red_coin_balance(reloaded) == 1000
    assert "vital_core" in reloaded.data["loadout"]["owned_upgrades"]
    assert reloaded.data["loadout"]["shop_offers"][0] is None


# ---------------------------------------------------------------------------
# Боевые сцены: смерть, победа, читы, сдача, сюжет, меню
# ---------------------------------------------------------------------------

def _battle(app, mode="anya", difficulty="normal"):
    from game.game.battle import BattleScene
    app.settings.set("difficulty", difficulty)
    b = BattleScene(app, mode=mode)
    app.set_scene(b)
    return b


def test_battle_death_awards_once_and_shows_on_death_screen(app):
    b = _battle(app)
    b.battle_time = 180.0
    b.boss_max_hp = 9600.0
    b.boss_hp = 9600.0 * 0.90  # снесено ровно 10%
    b._enter_death()
    reward = b._death_snapshot["coin_reward"]
    assert reward["total"] >= COIN_MIN_REWARD
    assert red_coin_balance(app.profile) == reward["total"]
    assert any("Новый прогресс" in line["label"] for line in reward["lines"])

    # Повторный вход на экран смерти награду не дублирует.
    b._enter_death()
    assert red_coin_balance(app.profile) == reward["total"]

    b.death_t = DISAPPOINTED_AT + 0.5
    with capture_rendered_texts() as texts:
        app.draw()
    assert any("Красные монеты" in t for t in texts)


def test_battle_victory_awards_and_shows_breakdown(app):
    b = _battle(app)
    b.battle_time = 300.0
    b.boss_hp = 1.0
    b._enter_victory()
    reward = b._coin_reward
    assert reward is not None and reward["win"] is True
    assert reward["total"] > 3000  # победа на «Честном 67» — тысячи, не десятки
    assert red_coin_balance(app.profile) == reward["total"]

    if b.dialogue is not None:
        b.dialogue.stop()
    with capture_rendered_texts() as texts:
        b._draw_victory_overlay(app.canvas)
    joined = " ".join(texts)
    assert "Красные монеты" in joined
    assert "Победа над Сергеем" in joined


def test_battle_cheats_block_coins_on_win_and_death(app):
    b = _battle(app)
    b.cheats_used = True
    b._enter_victory()
    assert b._coin_reward["total"] == 0 and b._coin_reward["reason"] == "cheats"
    assert red_coin_balance(app.profile) == 0

    # Один только активный флаг чита (без защёлки консоли) — тоже 0.
    b2 = _battle(app, difficulty="nightmare")
    b2.cheat_god = True
    b2.battle_time = 180.0
    b2.boss_max_hp = 9600.0
    b2.boss_hp = 9600.0 * 0.5
    b2._enter_death()
    assert b2._death_snapshot["coin_reward"]["total"] == 0
    assert red_coin_balance(app.profile) == 0


def test_battle_surrender_repeat_does_not_farm(app):
    b = _battle(app)
    b.battle_time = 180.0
    b.boss_max_hp = 9600.0
    b.boss_hp = 9600.0 * 0.70  # 30% сноса
    b._enter_death(surrendered=True)
    first_total = b._death_snapshot["coin_reward"]["total"]
    assert first_total > 0

    b2 = _battle(app)
    b2.battle_time = 180.0
    b2.boss_max_hp = 9600.0
    b2.boss_hp = 9600.0 * 0.70
    b2._enter_death(surrendered=True)
    assert b2._death_snapshot["coin_reward"]["total"] == 0
    assert red_coin_balance(app.profile) == first_total


def test_story_battle_pays_no_coins(app):
    b = _battle(app)
    b.story_mode = True
    b.battle_time = 180.0
    b.boss_max_hp = 9600.0
    b.boss_hp = 9600.0 * 0.5
    b._enter_death()
    assert b._coin_reward["total"] == 0
    assert red_coin_balance(app.profile) == 0


def test_main_menu_shows_coin_reward_overlay_after_battle(app):
    b = _battle(app)
    b.battle_time = 180.0
    b.boss_max_hp = 9600.0
    b.boss_hp = 9600.0 * 0.90
    b._enter_death()

    menu = app.return_to_main_menu()
    # На первом запуске меню ещё может держать сетап шрифта/крови — закрываем его,
    # чтобы чек награды оказался верхним слоем, как у обычного игрока после сетапа.
    menu.dismiss_font_setup()
    menu.dismiss_tutorial()
    assert menu.coin_reward is not None
    assert menu.coin_reward["total"] >= COIN_MIN_REWARD

    with capture_rendered_texts() as texts:
        app.draw()
    joined = " ".join(texts)
    assert "Красные монеты за бой" in joined
    assert "Новый прогресс" in joined

    # Оверлей модальный, закрывается Esc и больше не всплывает.
    menu.update(0.016, _FakeInp(pressed={pygame.KSCAN_ESCAPE}))
    assert menu.coin_reward is None
    assert getattr(app, "_pending_coin_reward", None) is None


def test_cheat_reward_renders_single_clear_line_without_overlap(app):
    """В плашке победы и в оверлее главного меню читы — одна строка
    «x0 Читерский бой», без дублей и без наезда на призыв/плашку читов."""
    b = _battle(app)
    b.battle_time = 300.0
    b.cheats_used = True
    b.cheat_god = True
    b.boss_hp = 1.0
    b._enter_victory()
    b.finisher = None
    reward = b._coin_reward
    assert reward["lines"] == [{"label": "x0 Читерский бой", "amount": 0}]

    from tests.helpers import capture_draw_calls

    with capture_draw_calls() as calls:
        b._draw_victory_overlay(app.canvas)
    texts = [t for t, _ in calls]
    joined = " | ".join(texts)
    assert "x0 Читерский бой" in texts
    assert "Снесено" not in joined and "За читерский бой" not in joined

    by_text = dict(calls)
    title_y = by_text["Красные монеты: 0"][1]
    detail_y = by_text["x0 Читерский бой"][1]
    prompt_y = next(pos[1] for t, pos in calls if t.startswith("Финал на выбор игрока"))
    cheat_y = next(pos[1] for t, pos in calls if t.startswith("Читы:"))
    # Заголовок и разбивка идут друг под другом (шрифт 22 px), а разбивка
    # заканчивается выше призыва и плашки читов — ничего не налезает.
    assert detail_y >= title_y + 22
    assert detail_y + 22 <= prompt_y - 11
    assert prompt_y + 11 < cheat_y

    # Тот же результат в оверлее главного меню после возврата из боя.
    menu = app.return_to_main_menu()
    menu.dismiss_font_setup()
    menu.dismiss_tutorial()
    menu.coin_reward = dict(reward)
    menu.coin_reward["balance_after"] = 0
    with capture_rendered_texts() as menu_texts:
        app.draw(app.canvas)
    mjoined = " | ".join(menu_texts)
    assert "x0 Читерский бой" in menu_texts
    assert "Снесено" not in mjoined and "За читерский бой" not in mjoined
    assert "Красные монеты за бой" in mjoined
