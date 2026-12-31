# -*- coding: utf-8 -*-
"""Вёрстка магазина Навального и гардероба: текст всегда внутри своих плашек.

Раньше меню ломалось из-за того, что кегли запрашивались «на глаз» (10–16),
а Pixeloid живёт на сетке 9 px: `snap_pixel_size` превращал их в 18 px, и
подписи были вдвое крупнее, чем рассчитывала раскладка. Здесь проверяем
инварианты вёрстки, не завязываясь на конкретные числа:

* кегли в меню — только родные для пиксельного шрифта 9 / 18 / 27 (не мельче);
* ни одна плашка/кнопка/ячейка не выходит за панель и не наезжает на соседа;
* каждая подпись, название и цена реально влезают в отведённую им ширину
  (проверяем настоящими метриками шрифта, а не на глаз);
* описания витрины укладываются в отведённые строки целиком, без «…»;
* вёрстка держится и на втором шрифте игры (Fira Code), который выше Pixeloid.
"""
from __future__ import annotations

import random

import pygame
import pytest

from game.core.pixel_font import PIXEL_GRIDS, snap_pixel_size
from game.core.utils import wrap_text
from game.data.loadout import (PURCHASABLE_ITEMS, RARITIES, SHOP_REROLL_COST,
                               item_by_id, loadout_state)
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


def _set_font(app, font_id: str) -> None:
    app.settings.data["font_id"] = font_id
    app.fonts.settings = app.settings


def _day3(app, coins=5000):
    from game.core.coin_rewards import set_red_coin_balance
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app)
    app.set_scene(d)
    d.first_meeting_done = True
    d._meeting_started = True
    d.rng = random.Random(1234)
    set_red_coin_balance(app.profile, coins)
    d.coins = coins
    st = loadout_state(app.profile)
    st["owned_abilities"] = [i["id"] for i in PURCHASABLE_ITEMS if i["kind"] == "ability"]
    st["owned_upgrades"] = [i["id"] for i in PURCHASABLE_ITEMS if i["kind"] == "upgrade"]
    st["ability_slots"] = ["phase_blink", "shadow_dash", "mirror_parry",
                           "royal_shield", "blink"]
    st["upgrade_slots"] = ["vital_core", "swift_boots", None, None, None]
    st["shop_offers"] = [i["id"] for i in PURCHASABLE_ITEMS[:3]]
    d._save_loadout()
    return d


def _layout(app, mode: str) -> dict:
    return _day3(app)._loadout_layout(mode)


def _all_rects(lay: dict) -> list[tuple[str, pygame.Rect]]:
    """Все интерактивные и декоративные плашки раскладки с именами."""
    out: list[tuple[str, pygame.Rect]] = []
    for i, r in enumerate(lay["offers"]):
        out.append((f"offer{i}", r))
    for i, r in enumerate(lay["buys"]):
        out.append((f"buy{i}", r))
    if lay["reroll"] is not None:
        out.append(("reroll", lay["reroll"]))
    for i, r in enumerate(lay["ability_slots"]):
        out.append((f"ability{i}", r))
    for i, r in enumerate(lay["upgrade_slots"]):
        out.append((f"upgrade{i}", r))
    out.append(("ult", lay["ult_slot"]))
    for i, (_iid, r) in enumerate(lay["inventory"]):
        out.append((f"inv{i}", r))
    for key in ("inventory_rect", "hint_bar", "details"):
        if lay.get(key) is not None:
            out.append((key, lay[key]))
    return out


@pytest.mark.parametrize("mode", ["shop", "wardrobe"])
def test_layout_rects_stay_inside_panel_and_never_overlap(app, mode):
    lay = _layout(app, mode)
    panel = lay["panel"]
    assert panel.left >= 0 and panel.top >= 0
    assert panel.right <= 1280 and panel.bottom <= 720, "панель обязана влезать в холст"
    rects = _all_rects(lay)
    for name, rect in rects:
        assert panel.contains(rect), f"{mode}: {name} вылезает за панель {rect}"
    # Кнопка покупки живёт ВНУТРИ своей карточки — это единственное вложение.
    for card, buy in zip(lay["offers"], lay["buys"]):
        assert card.contains(buy), f"{mode}: кнопка «Купить» вылезла из карточки"
    # Всё остальное — отдельные блоки: никаких наездов друг на друга.
    for i, (name_a, a) in enumerate(rects):
        for name_b, b in rects[i + 1:]:
            if a.contains(b) or b.contains(a):
                continue
            assert not a.colliderect(b), f"{mode}: {name_a} наезжает на {name_b}"


@pytest.mark.parametrize("mode", ["shop", "wardrobe"])
def test_layout_uses_native_pixel_sizes_not_smaller(app, mode):
    """Кегли меню — родные 9 / 18 / 27 (сетка Pixeloid), и их не уменьшали."""
    grid = PIXEL_GRIDS["PixeloidSans.ttf"]
    assert (PX_SMALL, PX_BODY, PX_TITLE) == (9, 18, 27)
    for size in (PX_SMALL, PX_BODY, PX_TITLE):
        assert snap_pixel_size(size, grid) == size, "кегль обязан быть на сетке 9 px"
    # Пользователь просил не мельчить: тело текста — не меньше двух клеток сетки.
    assert PX_BODY >= 2 * grid
    lay = _layout(app, mode)
    assert lay["metrics"]["body_h"] >= 2 * grid
    # Ячейки не меньше иконки + подписи.
    assert lay["metrics"]["slot"] >= 72 and lay["metrics"]["cell"] >= 60


@pytest.mark.parametrize("font_id", ["pixeloid", "fira_code"])
@pytest.mark.parametrize("mode", ["shop", "wardrobe"])
def test_item_captions_fit_cells(app, font_id, mode):
    """Короткие имена предметов влезают в ячейки слота и инвентаря."""
    _set_font(app, font_id)
    try:
        lay = _layout(app, mode)
        fm = app.fonts
        cell_w = lay["inventory"][0][1].w - 8
        slot_w = lay["ability_slots"][0].w - 8
        for it in PURCHASABLE_ITEMS:
            short = it["short"]
            best = min(fm.current(PX_SMALL, bold=b).size(short)[0] for b in (True, False))
            assert best <= cell_w, (f"{font_id}: «{short}» ({best}px) шире ячейки {cell_w}px")
            assert best <= slot_w, (f"{font_id}: «{short}» шире слота {slot_w}px")
        # Клавиши-бейджи: «Пробел» — самая длинная подпись слота.
        key_w = max(fm.current(PX_SMALL, bold=True).size(k)[0]
                    for k in ("Пробел", "ПКМ", "R", "Q", "E", "F"))
        assert key_w <= lay["ability_slots"][0].w - 12
    finally:
        _set_font(app, "pixeloid")


@pytest.mark.parametrize("font_id", ["pixeloid", "fira_code"])
def test_shop_offer_texts_fit_cards(app, font_id):
    """Названия, редкости, цены и описания витрины не вылезают из карточек."""
    _set_font(app, font_id)
    try:
        d = _day3(app)
        lay = d._loadout_layout("shop")
        fm = app.fonts
        m = lay["card_metrics"]
        f_name = fm.current(PX_BODY, bold=True)
        f_small = fm.current(PX_SMALL, bold=True)
        f_desc = fm.current(PX_BODY)
        # Подпись «СПОСОБНОСТЬ»/«УЛУЧШЕНИЕ» опущена от верха карточки и не
        # наезжает на название: между строками всегда есть зазор.
        assert m["kind_y"] >= 10
        assert m["name_y"] >= m["kind_y"] + m["small_h"] + 3
        assert m["rar_y"] >= m["name_y"] + m["body_h"] + 3
        for idx, card in enumerate(lay["offers"]):
            tw = card.right - (card.x + 64) - 12
            for it in PURCHASABLE_ITEMS:
                assert f_name.size(it["name"])[0] <= tw, f"«{it['name']}» шире шапки"
                rarity = RARITIES[it["rarity"]]["label"]
                assert f_small.size(rarity)[0] <= tw
                assert f_small.size("СПОСОБНОСТЬ")[0] <= tw
                assert f_small.size("УЛУЧШЕНИЕ")[0] <= tw
            buy = lay["buys"][idx]
            for it in PURCHASABLE_ITEMS:
                label = f"Купить · {it['price']} монет"
                assert f_name.size(label)[0] <= buy.w - 16, f"«{label}» не влезает в кнопку"
            # Описание целиком, без обрезки: все слова влезают в отведённые строки.
            for it in PURCHASABLE_ITEMS:
                lines = wrap_text(f_desc, it["desc"], card.w - 28)
                assert len(lines) <= m["desc_lines"], (
                    f"описание «{it['name']}» не влезает в {m['desc_lines']} строки")
                assert " ".join(lines).split() == it["desc"].split(), "текст описания потерян"
        # Кнопка реролла: «Реролл · 1 500» целиком внутри плашки.
        rr = lay["reroll"]
        price_txt = str(SHOP_REROLL_COST)
        assert (f_name.size("Реролл · ")[0] + f_name.size(price_txt)[0]) <= rr.w - 20
    finally:
        _set_font(app, "pixeloid")


@pytest.mark.parametrize("font_id", ["pixeloid", "fira_code"])
@pytest.mark.parametrize("mode", ["shop", "wardrobe"])
def test_header_texts_do_not_collide(app, font_id, mode):
    """Заголовок, монеты, подзаголовок и реролл занимают каждый своё место."""
    _set_font(app, font_id)
    try:
        d = _day3(app, coins=999999)
        lay = d._loadout_layout(mode)
        fm = app.fonts
        panel, pad = lay["panel"], lay["pad"]
        inner_w = panel.w - pad * 2
        f_title = fm.current(PX_TITLE, bold=True)
        f_body = fm.current(PX_BODY, bold=True)
        title = "Алексей Навальный" if mode == "shop" else "Гардероб"
        coins = f"Монет: {d.coins}"
        coins_w = f_body.size(coins)[0]
        assert f_title.size(title)[0] <= inner_w - coins_w - 48, "заголовок дотянется до монет"
        assert coins_w <= inner_w // 2, "монеты шире половины панели"
        assert f_body.size(coins)[1] <= lay["subtitle_y"] - lay["title_y"]
        subtitle = ("«Привет, брат. Способности и улучшения. Реролл — дело техники.»"
                    if mode == "shop" else
                    "Шкафчики у лестницы: перетаскивай способности и улучшения по слотам.")
        assert fm.current(PX_BODY).size(subtitle)[0] <= inner_w
        assert lay["subtitle_y"] + fm.current(PX_BODY).get_height() <= lay["divider_y"]
        if lay["reroll"] is not None:
            rr = lay["reroll"]
            assert rr.bottom <= lay["divider_y"], "реролл наезжает на разделитель шапки"
            assert rr.top >= lay["title_y"] + fm.current(PX_BODY).get_height() + 8
    finally:
        _set_font(app, "pixeloid")


@pytest.mark.parametrize("font_id", ["pixeloid", "fira_code"])
@pytest.mark.parametrize("mode", ["shop", "wardrobe"])
def test_sections_end_before_hint_bar(app, font_id, mode):
    """Контент заканчивается до полосы подсказок — ничего не «уезжает» под неё."""
    _set_font(app, font_id)
    try:
        lay = _layout(app, mode)
        bar = lay["hint_bar"]
        assert bar.bottom <= lay["panel"].bottom - lay["pad"] + 1
        last_row = max(lay["inventory_rect"].bottom,
                       max((r.bottom for r in lay["upgrade_slots"]), default=0),
                       max((r.bottom for r in lay["offers"]), default=0))
        assert last_row <= bar.top, "последний ряд залез под полосу подсказок"
        # Вертикальный порядок разделов: способности → улучшения → инвентарь.
        assert lay["ability_label_y"] < lay["upgrade_label_y"] < lay["inventory_label_y"]
        assert lay["ability_slots"][0].top > lay["ability_label_y"]
        assert lay["upgrade_slots"][0].top > lay["upgrade_label_y"]
        assert lay["inventory_rect"].top > lay["inventory_label_y"]
    finally:
        _set_font(app, "pixeloid")


def test_details_card_holds_full_description(app):
    """Правая карточка вмещает самое длинное описание целиком (без «…»)."""
    d = _day3(app)
    for mode in ("shop", "wardrobe"):
        lay = d._loadout_layout(mode)
        box = lay["details"]
        fm = app.fonts
        f_body = fm.current(PX_BODY)
        lh = f_body.get_height() + 1
        f_title = fm.current(PX_TITLE, bold=True)
        small_h = fm.current(PX_SMALL, bold=True).get_height()
        # Столько же места, сколько оставляет _draw_loadout_details под текст.
        free = (box.bottom - (box.y + 10 + small_h + 7 + 9
                              + max(f_title.get_height() + small_h + 12, 76)) - 12)
        max_lines = max(2, free // lh)
        for it in PURCHASABLE_ITEMS:
            lines = wrap_text(f_body, it["desc"], box.w - 32)
            assert len(lines) <= max_lines, (
                f"{mode}: описание «{it['name']}» не влезает в карточку")


def test_shop_and_wardrobe_draw_any_state(app):
    """Отрисовка не падает и не вылезает за холст на любом состоянии витрины."""
    d = _day3(app)
    st = loadout_state(app.profile)
    states = [
        [i["id"] for i in PURCHASABLE_ITEMS[:3]],
        [None, None, None],
        [PURCHASABLE_ITEMS[0]["id"], None, None],
        [],
    ]
    th = current_theme(app.settings)
    surf = pygame.Surface((1280, 720))
    for offers in states:
        st["shop_offers"] = list(offers)
        d._save_loadout()
        for mode in ("shop", "wardrobe"):
            surf.fill((30, 24, 34))
            if mode == "shop":
                d._draw_shop(surf, th)
            else:
                d._draw_wardrobe(surf, th)
            # Панель нарисована и не «съехала» в край холста.
            lay = d._loadout_layout(mode)
            assert lay["panel"].right <= 1280 and lay["panel"].bottom <= 720


def test_drag_and_hover_use_layout_centers(app):
    """Drag&drop и подсказка под курсором работают по новым (крупным) ячейкам."""
    d = _day3(app)
    d.phase = "wardrobe"
    lay = d._loadout_layout("wardrobe")
    src, dst = lay["ability_slots"][0], lay["ability_slots"][4]
    d._update_wardrobe(0.016, _MouseInp(mouse=src.center, pressed_mouse=(1,)))
    assert d._drag is not None and d._drag["item_id"] == "phase_blink"
    d._update_wardrobe(0.016, _MouseInp(mouse=dst.center, released_mouse=(1,)))
    st = loadout_state(app.profile)
    assert st["ability_slots"][0] == "blink" and st["ability_slots"][4] == "phase_blink"

    # Наведение на ячейку слота отдаёт её же предмет для карточки описания.
    lay = d._loadout_layout("wardrobe")
    hover_pos = lay["upgrade_slots"][0].center
    d._update_wardrobe(0.016, _MouseInp(mouse=hover_pos))
    assert d._loadout_hover == "vital_core"
    assert item_by_id(d._loadout_hover)["name"] == "Живучее ядро"


def test_inventory_scrolls_and_every_item_is_reachable(app):
    """Инвентарь листается колесом: любой предмет можно докрутить до видимой части."""
    from game.data.loadout import inventory as loadout_inventory
    d = _day3(app)
    st = loadout_state(d._loadout_profile())
    inv = loadout_inventory(st)
    assert len(inv) > 14, "в инвентаре больше предметов, чем влезает в один ряд"
    for mode in ("shop", "wardrobe"):
        d._inv_scroll = 0
        seen: set[str] = set()
        _rows, _vis, max_scroll = d._loadout_layout(mode)["inventory_rows"]
        assert max_scroll > 0, f"{mode}: инвентарь обязан листаться"
        for step in range(max_scroll + 1):
            d._inv_scroll = step
            lay = d._loadout_layout(mode)
            for item_id, rect in lay["inventory"]:
                assert lay["panel"].contains(rect), f"{mode}: {item_id} вылез за панель"
                assert rect.bottom <= lay["hint_bar"].top
                seen.add(item_id)
        assert seen == set(inv), f"{mode}: не все предметы достижимы прокруткой"
        d._inv_scroll = 0
