# -*- coding: utf-8 -*-
"""ТикТоки у Навального: 500 монет за уникальный ролик, пропуск через 30 с."""
from __future__ import annotations

import random

import pygame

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


def test_navalny_menu_tiktok_opens_price_dialog_and_pays(app):
    """«ТикТоки» сначала показывает цену и окно оплаты, покупка — по «Оплатить»."""
    from game.core.coin_rewards import set_red_coin_balance as _set
    from tests.helpers import click_pos
    from tests.test_chess_match import _drive_to_walk, _shop_entry_scene

    d = _shop_entry_scene(app)
    _drive_to_walk(d)

    # Без монет: открывается окно оплаты, но «Оплатить» ничего не покупает.
    _set(app.profile, 0)
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[1].center)
    assert d.phase == "navalny_menu" and app.video_overlay is None
    assert d._tiktok_confirm is not None, "не открылось окно оплаты ТикТока"
    click_pos(app, d._tiktok_confirm["pay_rect"].center)
    assert app.video_overlay is None and red_coin_balance(app.profile) == 0
    assert d._tiktok_confirm is None, "окно оплаты должно закрыться"

    # С монетами: «Оплатить» — ролик за 500, пропуск через 30 с, баланс списан.
    _set(app.profile, TIKTOK_SHOP_PRICE + 100)
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[1].center)
    assert d._tiktok_confirm is not None and app.video_overlay is None
    click_pos(app, d._tiktok_confirm["pay_rect"].center)
    ov = app.video_overlay
    assert ov is not None and ov.mode == "tiktok"
    assert ov.skip_threshold() == TIKTOK_SHOP_SKIP_AFTER
    assert red_coin_balance(app.profile) == 100
    assert len(app.profile.data["tiktok_shop_bought"]) == 1


def test_tiktok_price_is_shown_on_button_and_in_panel(app):
    """Цена (500 монет) и баланс видны прямо в меню Навального — без кликов."""
    from game.core.coin_rewards import set_red_coin_balance as _set
    from tests.helpers import capture_rendered_texts
    from tests.test_chess_match import _drive_to_walk, _shop_entry_scene

    d = _shop_entry_scene(app)
    _drive_to_walk(d)
    _set(app.profile, 620)
    d._open_navalny_menu()
    with capture_rendered_texts() as texts:
        app.draw(app.canvas)
    assert f"{TIKTOK_SHOP_PRICE} монет" in texts, "на кнопке «ТикТоки» нет цены"
    assert "Монеты: 620" in texts, "в панели не виден баланс монет"


def test_tiktok_dialog_cancel_closes_without_paying(app):
    """«Отмена» и Esc закрывают окно оплаты, ничего не списывая."""
    from game.core.coin_rewards import set_red_coin_balance as _set
    from tests.helpers import click_pos, press_key
    from tests.test_chess_match import _drive_to_walk, _shop_entry_scene

    d = _shop_entry_scene(app)
    _drive_to_walk(d)
    _set(app.profile, 900)

    # «Отмена».
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[1].center)
    click_pos(app, d._tiktok_confirm["cancel_rect"].center)
    assert d._tiktok_confirm is None
    assert d.phase == "navalny_menu" and app.video_overlay is None
    assert red_coin_balance(app.profile) == 900

    # Esc.
    click_pos(app, d._navalny_menu_buttons[1].center)
    assert d._tiktok_confirm is not None
    press_key(app, pygame.KSCAN_ESCAPE)
    assert d._tiktok_confirm is None
    assert red_coin_balance(app.profile) == 900
    assert app.video_overlay is None


def test_tiktok_dialog_explains_not_enough_coins_and_sold_out(app):
    """В окне оплаты честно написано, сколько не хватает и когда всё куплено."""
    from game.core.coin_rewards import set_red_coin_balance as _set
    from tests.helpers import capture_rendered_texts
    from tests.test_chess_match import _drive_to_walk, _shop_entry_scene

    d = _shop_entry_scene(app)
    _drive_to_walk(d)

    _set(app.profile, 120)
    d._open_navalny_menu()
    d._open_tiktok_confirm()
    with capture_rendered_texts() as texts:
        app.draw(app.canvas)
    assert any("Просмотр стоит 500" in t for t in texts)
    assert any("Не хватает 380 монет" in t for t in texts)

    app.profile.data["tiktok_shop_bought"] = list(TIKTOK_VIDEO_IDS)
    _set(app.profile, 900)
    with capture_rendered_texts() as texts:
        app.draw(app.canvas)
    assert any("уже куплены" in t for t in texts)
    d._close_tiktok_confirm()
    d._close_navalny_menu()
