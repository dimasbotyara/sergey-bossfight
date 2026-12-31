# -*- coding: utf-8 -*-
"""ТикТоки у Навального: 500 монет за уникальный ролик, пропуск через 30 с."""
from __future__ import annotations

import random

from game.core.coin_rewards import red_coin_balance, set_red_coin_balance
from game.game.tiktok_shop import TIKTOK_SHOP_PRICE, TIKTOK_SHOP_SKIP_AFTER, buy_tiktok
from game.video_player import TIKTOK_VIDEO_IDS, VideoOverlay


class _Profile:
    def __init__(self, coins: int):
        self.data = {"coins": {}, "tiktok_shop_bought": []}
        set_red_coin_balance(self, coins, save=False)
        self.saves = 0

    def save(self):
        self.saves += 1


def test_each_video_sold_once_and_costs_500():
    prof = _Profile(coins=TIKTOK_SHOP_PRICE * 2)
    rng = random.Random(1)
    first, _ = buy_tiktok(prof, rng)
    second, _ = buy_tiktok(prof, rng)
    assert first is not None and second is not None
    assert first != second                      # уникальные: повтора не бывает
    assert red_coin_balance(prof) == 0          # две покупки по 500 списаны
    assert prof.data["tiktok_shop_bought"] == [first, second]


def test_not_enough_coins_sells_nothing():
    prof = _Profile(coins=TIKTOK_SHOP_PRICE - 1)
    vid, msg = buy_tiktok(prof, random.Random(0))
    assert vid is None and "Не хватает" in msg
    assert red_coin_balance(prof) == TIKTOK_SHOP_PRICE - 1
    assert prof.data["tiktok_shop_bought"] == []


def test_sold_out_when_all_bought():
    prof = _Profile(coins=10_000_000)
    prof.data["tiktok_shop_bought"] = list(TIKTOK_VIDEO_IDS)
    vid, msg = buy_tiktok(prof, random.Random(0))
    assert vid is None and "куплены" in msg
    assert red_coin_balance(prof) == 10_000_000


class _FakeApp:
    class _Sounds:
        def play_video_audio(self, *a, **k):
            pass

        def stop_video_audio(self):
            pass

    def __init__(self):
        self.sounds = self._Sounds()
        self.music = None
        self.emote_sys = None


def test_shop_tiktok_skips_only_after_30_seconds():
    ov = VideoOverlay(_FakeApp(), TIKTOK_VIDEO_IDS[0], mode="tiktok", skip_after=TIKTOK_SHOP_SKIP_AFTER)
    assert ov.skip_threshold() == TIKTOK_SHOP_SKIP_AFTER
    ov.elapsed_real = 10.5
    assert not ov.can_skip()                    # обычный ТикТок уже бы открыл пропуск
    ov.elapsed_real = 30.0
    assert ov.can_skip()


def test_navalny_menu_tiktok_button_sells_and_plays(app):
    from game.core.coin_rewards import set_red_coin_balance as _set
    from tests.helpers import click_pos
    from tests.test_chess_match import _drive_to_walk, _shop_entry_scene

    d = _shop_entry_scene(app)
    _drive_to_walk(d)
    _set(app.profile, TIKTOK_SHOP_PRICE + 100)

    # Без монет кнопка ничего не запускает и меню остаётся открытым.
    _set(app.profile, 0)
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[1].center)
    assert d.phase == "navalny_menu" and app.video_overlay is None

    # С монетами — ролик за 500, пропуск через 30 с, баланс списан.
    _set(app.profile, TIKTOK_SHOP_PRICE + 100)
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[1].center)
    ov = app.video_overlay
    assert ov is not None and ov.mode == "tiktok"
    assert ov.skip_threshold() == TIKTOK_SHOP_SKIP_AFTER
    assert red_coin_balance(app.profile) == 100
    assert len(app.profile.data["tiktok_shop_bought"]) == 1
