# -*- coding: utf-8 -*-
"""Снаряжение: магазин способностей/улучшений, гардероб, drag-and-drop.

Проверяем: каталог (5 стартовых способностей + 5 усиленных + 10 улучшений,
редкости и цены под экономику красных монет), витрина из 3 случайных
предметов с сохранением и рероллом за 1500, слоты гардероба (5 способностей
+ 5 улучшений, ульта фембоя не заменяется), перетаскивание между слотами и
инвентарём, шкафчики (97–99, 70) с дальностью 1 тайл, действие снаряжения
в бою (статы, щит/блинк/рывок на чужих клавишах, феникс) и иконки-тайлы
Kenney по tile_definitions.json.
"""
from __future__ import annotations

import json
import math
import random

import pygame
import pytest

from game.core.coin_rewards import (compute_coin_reward, credit_red_coins,
                                    red_coin_balance, set_red_coin_balance)
from game.core.config import COIN_MIN_REWARD, COIN_RED, MODE_ANYA, asset
from game.data.loadout import (ABILITIES, GIFT_ITEM_IDS, OFFERABLE_ITEM_IDS,
                               PURCHASABLE_ITEMS, RARITIES, SHOP_REROLL_COST,
                               STARTER_FORCE_OFFER_ID, UPGRADES, buy_shop_offer,
                               derive_stats, drop_item, ensure_shop_offers,
                               equip_item, inventory, is_owned, item_by_id,
                               loadout_state, reroll_shop_offers,
                               roll_shop_offers, sanitize_loadout_state,
                               unequip_item)


def _profile(tmp_path):
    from game.core.save_manager import ProfileData
    return ProfileData(path=tmp_path / "profile.json")


# ---------------------------------------------------------------------------
# Каталог, цены, редкости, иконки
# ---------------------------------------------------------------------------

def test_catalog_counts_and_starter_abilities():
    # 5 стартовых + «Подкоп»-подарок + 19 покупных способностей.
    assert len(ABILITIES) == 25
    starters = [a for a in ABILITIES if a["starter"]]
    assert [a["id"] for a in starters] == ["dash", "slash", "parry", "shield", "blink"]
    # Бесплатный «Подкоп» — подарок витрины, а не стартовая выдача.
    assert GIFT_ITEM_IDS == (STARTER_FORCE_OFFER_ID,)
    gift = item_by_id(STARTER_FORCE_OFFER_ID)
    assert gift["price"] == 0 and gift["base"] == "dig" and not gift["starter"]
    bought = [a for a in ABILITIES if not a["starter"] and not a.get("gift")]
    assert {a["base"] for a in bought} == {
        "dash", "slash", "parry", "shield", "blink", "time_stop", "time_machine"}
    assert {"thorn_shield", "mana_cleave", "double_dash", "time_machine"} <= {a["id"] for a in bought}
    # Парирование остаётся как есть: его усиленная версия — старая, новых нет.
    assert [a["id"] for a in bought if a["base"] == "parry"] == ["mirror_parry"]
    assert len(UPGRADES) == 23
    assert len(PURCHASABLE_ITEMS) == 42
    assert len(OFFERABLE_ITEM_IDS) == 43


def test_new_ability_and_upgrade_parameters():
    """Числа новых предметов: колючка ÷3, разрез ⅘ мана-выстрела, пассивки."""
    # Колючка: щит на 45 HP/3.5 c, урон отражения делится на 3.
    st = sanitize_loadout_state(None)
    st["owned_abilities"].append("thorn_shield")
    st["ability_slots"][3] = "thorn_shield"
    sp = derive_stats(st)["ability_params"]["shield"]
    assert sp["thorn"] is True and sp["thorn_div"] == 3 and sp["hp"] == 45.0
    # Разрез: не отражает, бьёт ⅘ от 18 = 14.4, стоит 2.5 маны.
    st = sanitize_loadout_state(None)
    st["owned_abilities"].append("mana_cleave")
    st["ability_slots"][1] = "mana_cleave"
    sl = derive_stats(st)["ability_params"]["slash"]
    assert sl["cleave"] is True
    assert sl["dmg_base"] == pytest.approx(18.0 * 0.8)
    assert sl["cost_base"] == pytest.approx(2.5)
    # «Второй шанс» так и не завезли, зато есть «Предсмертный рывок» и «Вампирский клык».
    assert "second_wind" not in {u["id"] for u in UPGRADES}
    assert "death_dash" in {u["id"] for u in UPGRADES}       # «Предсмертный рывок»
    assert "vampiric_fang" in {u["id"] for u in UPGRADES}
    assert item_by_id("mana_cleave")["rarity"] == "rare"
    assert item_by_id("mana_cleave")["price"] == 11000
    assert item_by_id("thorn_shield")["rarity"] == "rare"


def test_prices_fit_coin_economy():
    by_rarity = {}
    for it in PURCHASABLE_ITEMS:
        by_rarity.setdefault(it["rarity"], []).append(it["price"])
    assert set(by_rarity) == {"common", "rare", "epic", "legendary"}
    # Диапазоны редкости не пересекаются и растут с редкостью.
    assert max(by_rarity["common"]) < min(by_rarity["rare"])
    assert max(by_rarity["rare"]) < min(by_rarity["epic"])
    assert max(by_rarity["epic"]) < min(by_rarity["legendary"])
    # Цены специально выше старых: они считаются от средней выплаты за победу
    # по всем пяти сложностям, поэтому каждую редкость надо гриндить.
    # Первая победа в среднем: 3100/3650/4425/5525/6850 -> 4710.
    # Повторная победа в среднем: 1100/1450/1925/2625/3450 -> 2110.
    difficulties = ("story", "easy", "normal", "hard", "nightmare")
    first_wins = [compute_coin_reward(mode="anya", difficulty=d, win=True,
                                      pct_dealt=100.0, battle_time=300.0)["total"]
                  for d in difficulties]
    repeat_wins = [compute_coin_reward(mode="anya", difficulty=d, win=True,
                                       pct_dealt=100.0, battle_time=300.0,
                                       paid_best_pct=100.0)["total"]
                   for d in difficulties]
    avg_first = sum(first_wins) / len(first_wins)
    avg_repeat = sum(repeat_wins) / len(repeat_wins)
    assert abs(avg_first - 4710) < 1
    assert abs(avg_repeat - 2110) < 1

    # Обычная редкость — около одной средней первой победы и заметно больше
    # минимального заработка за вход в бой (250).
    assert min(by_rarity["common"]) > COIN_MIN_REWARD
    assert max(by_rarity["common"]) <= avg_first
    # Редкая — больше одной средней первой победы, до ~2.4 (верхняя
    # граница чуть расширена под «Разрез маной» за 11 000 — по просьбе автора
    # он остаётся редким, хотя и дороже остальных редких).
    assert min(by_rarity["rare"]) > avg_first
    assert max(by_rarity["rare"]) <= 2.4 * avg_first
    # Эпическая — несколько побед подряд (4–6 средних первых).
    assert min(by_rarity["epic"]) > 4 * avg_first
    assert max(by_rarity["epic"]) <= 6 * avg_first
    # Легендарная — больше десятка средних первых побед: долгий гриндинг.
    legendary = by_rarity["legendary"][0]
    assert legendary > 12 * avg_first
    assert legendary <= 14 * avg_first
    assert SHOP_REROLL_COST == 1500
    assert SHOP_REROLL_COST > COIN_MIN_REWARD


def test_icons_are_named_kenney_tiles():
    defs = json.loads((asset("kenney_1-bit-pack") / "tile_definitions.json")
                      .read_text(encoding="utf-8"))
    tiles = defs["tiles"]
    for it in (*ABILITIES, *UPGRADES):
        entry = tiles[str(it["icon"])]
        assert entry["type"] == "icon", (it["id"], entry)
        assert entry["name"], it["id"]
    # Ключевые иконки именно те, что названы автором в tile_definitions.json.
    assert tiles["218"]["name"] == "yellow-eye-watch-left"   # фазовый прыжок
    assert tiles["235"]["name"] == "shield-royal"            # королевский щит
    assert tiles["770"]["name"] == "heart-emote"             # сердце фембоя
    assert tiles["529"]["name"] == "heart"                   # живучее ядро
    assert tiles["348"]["name"] == "closet-closed"           # шкафчик гардероба


# ---------------------------------------------------------------------------
# Состояние: санитизация, магазин, слоты
# ---------------------------------------------------------------------------

def test_default_loadout_matches_old_abilities():
    st = sanitize_loadout_state(None)
    assert st["ability_slots"] == ["dash", "slash", "parry", "shield", "blink"]
    assert st["upgrade_slots"] == [None] * 5
    assert st["shop_offers"] is None
    stats = derive_stats(st)
    assert stats["max_hp_bonus"] == 0 and stats["boss_dmg_mult"] == 1.0
    assert stats["ability_params"]["shield"]["hp"] == 45.0
    assert stats["ability_params"]["blink"]["range_mult"] == 1.0


def test_corrupt_loadout_is_sanitized(tmp_path):
    prof = _profile(tmp_path)
    prof.data["loadout"] = {
        "owned_abilities": ["dash", "femboy", "phase_blink", 42, "nope"],
        "owned_upgrades": ["swift_boots", "swift_boots", "bad"],
        "ability_slots": ["phase_blink", "dash", "dash", None, "ult"],
        "upgrade_slots": ["swift_boots", "phase_blink"],
        "shop_offers": ["vital_core", "phase_blink", "bad"],
        "shop_rerolls": "x",
    }
    from game.core.save_manager import ProfileData
    prof.save()
    reloaded = ProfileData(path=prof.path)
    st = reloaded.data["loadout"]
    assert "femboy" not in st["owned_abilities"] and "ult" not in st["ability_slots"]
    assert "phase_blink" in st["owned_abilities"]      # стартовые восстановлены
    assert set(st["owned_abilities"]) >= {"dash", "slash", "parry", "shield", "blink"}
    assert len(st["ability_slots"]) == 5 and len(st["upgrade_slots"]) == 5
    assert len({x for x in st["ability_slots"] if x}) == len(
        [x for x in st["ability_slots"] if x])       # без дублей
    assert st["upgrade_slots"][0] == "swift_boots"
    assert st["upgrade_slots"][1] is None             # способность не лезет в улучшения
    assert st["shop_offers"] == ["vital_core", None, None]  # купленное/битое — пусто
    assert st["shop_rerolls"] == 0


def test_shop_offers_roll_persist_and_buy(tmp_path):
    prof = _profile(tmp_path)
    credit_red_coins(prof, 10000, save=False)
    st = loadout_state(prof)
    offers = roll_shop_offers(st, random.Random(42))
    # Первая карточка — всегда бесплатный «Подкоп», две дальше — покупные.
    assert offers[0] == STARTER_FORCE_OFFER_ID
    assert len(offers) == 3 and len(set(offers)) == 3
    assert all(o and not is_owned(st, o) for o in offers)
    assert all(item_by_id(o)["price"] > 0 for o in offers[1:])
    prof.save()

    from game.core.save_manager import ProfileData
    reloaded = ProfileData(path=prof.path)
    st2 = loadout_state(reloaded)
    assert st2["shop_offers"] == offers               # витрина сохранилась
    assert ensure_shop_offers(st2, random.Random(999)) == offers  # не перероллилась

    balance_before = red_coin_balance(reloaded)
    # Сначала забираем бесплатный подкоп (0 монет).
    ok_gift, _msg = buy_shop_offer(reloaded, 0)
    assert ok_gift and red_coin_balance(reloaded) == balance_before
    assert STARTER_FORCE_OFFER_ID in loadout_state(reloaded)["owned_abilities"]
    assert loadout_state(reloaded)["shop_offers"][0] is None
    # Теперь покупка платной карточки списывает цену и пишется в профиль.
    price = item_by_id(offers[1])["price"]
    ok, _msg = buy_shop_offer(reloaded, 1)
    assert ok
    assert red_coin_balance(reloaded) == balance_before - price
    again = ProfileData(path=prof.path)
    st3 = loadout_state(again)
    assert offers[1] in (st3["owned_abilities"] + st3["owned_upgrades"])
    assert st3["shop_offers"][1] is None
    # Повторная покупка того же слота витрины невозможна.
    ok2, _ = buy_shop_offer(again, 1)
    assert not ok2


def test_shop_buy_insufficient_coins_and_reroll_cost(tmp_path):
    prof = _profile(tmp_path)
    st = loadout_state(prof)
    st["shop_offers"] = ["femboy_heart", None, None]
    ok, _ = buy_shop_offer(prof, 0)
    assert not ok and red_coin_balance(prof) == 0
    assert not is_owned(st, "femboy_heart")

    set_red_coin_balance(prof, SHOP_REROLL_COST - 1, save=False)
    ok, _ = reroll_shop_offers(prof, random.Random(1))
    assert not ok and st["shop_offers"] == ["femboy_heart", None, None]

    set_red_coin_balance(prof, SHOP_REROLL_COST + 500, save=False)
    ok, _ = reroll_shop_offers(prof, random.Random(1))
    assert ok and red_coin_balance(prof) == 500
    offers = st["shop_offers"]
    assert len(offers) == 3 and len({o for o in offers if o}) == len(
        [o for o in offers if o])
    from game.core.save_manager import ProfileData
    assert ProfileData(path=prof.path).data["loadout"]["shop_offers"] == offers


def test_shop_empty_when_everything_owned(tmp_path):
    prof = _profile(tmp_path)
    st = loadout_state(prof)
    for it in PURCHASABLE_ITEMS:
        key = "owned_abilities" if it["kind"] == "ability" else "owned_upgrades"
        if it["id"] not in st[key]:
            st[key].append(it["id"])
    # Всё покупное скуплено — на витрине остаётся только бесплатный подарок.
    assert roll_shop_offers(st, random.Random(3)) == [STARTER_FORCE_OFFER_ID, None, None]
    # Реролл, пока подарок не забрали, ещё осмыслен (он висит на витрине).
    st["owned_abilities"].append(STARTER_FORCE_OFFER_ID)
    assert roll_shop_offers(st, random.Random(3)) == [None, None, None]
    # Реролл в пустой витрине (всё, включая подарок, куплено) монеты не списывает.
    set_red_coin_balance(prof, 500, save=False)
    ok, _ = reroll_shop_offers(prof, random.Random(3))
    assert not ok and red_coin_balance(prof) == 500


def test_free_dig_gift_is_always_on_shop_until_taken(tmp_path):
    """«Подкоп» бесплатный, но НЕ на старте: висит в витрине, реролл его не смывает."""
    prof = _profile(tmp_path)
    st = loadout_state(prof)
    assert STARTER_FORCE_OFFER_ID not in st["owned_abilities"]
    assert not is_owned(st, STARTER_FORCE_OFFER_ID)
    # Сколько ни реролль — подкоп всегда первый на витрине.
    for seed in range(5):
        offers = roll_shop_offers(st, random.Random(seed))
        assert offers[0] == STARTER_FORCE_OFFER_ID
    # Старая витрина профиля без подкопа: ensure возвращает его на пустой слот.
    st["shop_offers"] = [None, "vital_core", None]
    assert ensure_shop_offers(st, random.Random(1))[0] == STARTER_FORCE_OFFER_ID
    # Забрали подарок — больше он в витрине не появляется.
    ok, msg = buy_shop_offer(prof, 0)
    assert ok and "Подкоп" in msg and red_coin_balance(prof) == 0
    assert is_owned(st, STARTER_FORCE_OFFER_ID)
    offers_after = roll_shop_offers(st, random.Random(7))
    assert STARTER_FORCE_OFFER_ID not in offers_after


def test_drag_and_drop_slot_logic():
    st = sanitize_loadout_state(None)
    # Перестановка двух способностей между слотами (рывок <-> блинк).
    assert drop_item(st, "ability", "blink", 4, 0)
    assert st["ability_slots"][0] == "blink" and st["ability_slots"][4] == "dash"
    # Снять в инвентарь и снова надеть из инвентаря на другой слот.
    assert drop_item(st, "ability", "blink", 0, "inventory")
    assert st["ability_slots"][0] is None and "blink" in inventory(st)
    assert drop_item(st, "ability", "blink", None, 2)
    assert st["ability_slots"][2] == "blink" and "blink" not in inventory(st)
    # Отмена (None) ничего не меняет; чужой вид в слот не лезет.
    before = list(st["ability_slots"])
    assert not drop_item(st, "ability", "blink", 2, None)
    assert st["ability_slots"] == before
    assert not equip_item(st, "upgrade", "blink", 0)
    assert not equip_item(st, "ability", "phase_blink", 0)  # не куплена

    # Улучшения: надеть купленное, заменить, снять — 5 слотов.
    st["owned_upgrades"] += ["vital_core", "swift_boots"]
    assert equip_item(st, "upgrade", "vital_core", 0)
    assert equip_item(st, "upgrade", "swift_boots", 0)   # замена: ядро в инвентарь
    assert st["upgrade_slots"][0] == "swift_boots"
    assert "vital_core" in inventory(st)
    assert unequip_item(st, "upgrade", 0)
    assert st["upgrade_slots"] == [None] * 5


def test_derive_stats_stacking_and_best_ability_version():
    st = sanitize_loadout_state(None)
    st["owned_upgrades"] += ["vital_core", "swift_boots", "sharp_mana", "boss_bane"]
    st["upgrade_slots"] = ["vital_core", "swift_boots", "sharp_mana", "boss_bane", None]
    st["owned_abilities"] += ["royal_shield", "phase_blink"]
    st["ability_slots"][3] = "royal_shield"    # щит заменён на королевский
    st["ability_slots"][4] = "phase_blink"     # блинк — на фазовый
    stats = derive_stats(st)
    assert stats["max_hp_bonus"] == 20
    assert stats["move_speed_mult"] == pytest.approx(1.12)
    assert stats["boss_dmg_mult"] == pytest.approx(1.20 * 1.35)
    assert stats["ability_params"]["shield"]["hp"] == 80.0
    assert stats["ability_params"]["shield"]["cost_base"] == 16.0
    assert stats["ability_params"]["blink"]["range_mult"] > 1.3
    assert stats["ability_params"]["dash"]["power_mult"] == 1.0  # база не тронута


# ---------------------------------------------------------------------------
# Бой: снаряжение действует, ульта не заменяется, клавиши переставляются
# ---------------------------------------------------------------------------

def _give(app, *ids):
    st = loadout_state(app.profile)
    for iid in ids:
        it = item_by_id(iid)
        key = "owned_abilities" if it["kind"] == "ability" else "owned_upgrades"
        if iid not in st[key]:
            st[key].append(iid)
    return st


def test_battle_default_loadout_unchanged(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.max_player_hp == 140.0 and b.player_hp == 140.0
    assert [b._slot_base(i) for i in range(5)] == [
        "dash", "slash", "parry", "shield", "blink"]
    assert b._slot_base(5) is None        # шестого слота нет: ульта отдельно
    b.player_mana = 100.0
    assert b.do_shield() and b.shield_hp == 45.0 and b.shield_timer == 3.5


def test_battle_upgrades_apply(app):
    st = _give(app, "vital_core", "sharp_mana", "mana_spring")
    st["upgrade_slots"][:3] = ["vital_core", "sharp_mana", "mana_spring"]
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.max_player_hp == 160.0 and b.player_hp == 160.0
    b.boss_max_hp = b.boss_hp = 100000.0
    dealt = b.damage_boss(100.0, source="player")
    assert dealt == pytest.approx(120.0)          # +20% от «Острого лезвия»
    b.player_mana = 50.0
    b._update_player(1.0 / 60.0, app.input)
    assert b.player_mana > 50.0 + 3.0 * 1.5 / 60.0 - 0.01  # реген ×1.5


def test_battle_royal_shield_and_femboy_heart(app):
    st = _give(app, "royal_shield", "femboy_heart")
    st["ability_slots"][3] = "royal_shield"
    st["upgrade_slots"][0] = "femboy_heart"
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.player_mana = 100.0
    assert b.do_shield()
    assert b.shield_hp == 80.0 and b.shield_timer == 5.0
    assert b.player_mana == pytest.approx(84.0)   # стоит 16, не 20
    b.femboy_timer = 0.0
    b.ult_cd = 0.0
    assert b.try_femboy_ult()
    assert b.femboy_timer == 22.0                 # 16 + 6 от «Сердца фембоя»
    assert b.ult_cd == pytest.approx(20.0)        # 25 × 0.8


def test_battle_phoenix_revives_once(app):
    st = _give(app, "phoenix_feather")
    st["upgrade_slots"][0] = "phoenix_feather"
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.player_hp = 5.0
    b.invuln_timer = b.parry_timer = 0.0
    b.shield_timer = b.shield_hp = 0.0
    assert b._hurt_player(9999.0, source="test_phoenix") is True
    assert b.state == "fight"
    assert b.player_hp == pytest.approx(140.0 * 0.30)
    assert b._phoenix_used
    b.player_hp = 5.0
    b.invuln_timer = 0.0
    b._hurt_player(9999.0, source="test_phoenix2")
    assert b.state != "fight"                     # второй раз умирает честно


def test_battle_ult_works_with_empty_ability_slots(app):
    st = loadout_state(app.profile)
    st["ability_slots"] = [None] * 5              # всё снято гардеробом…
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.try_femboy_ult()                     # …а ульта фембоя всё равно есть
    assert b.femboy_timer == 16.0 and b.ult_cd == 25.0


def test_battle_blink_moved_to_dash_key(app):
    st = loadout_state(app.profile)
    assert equip_item(st, "ability", "blink", 0)  # блинк теперь на Space-слоте
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b._slot_base(0) == "blink" and b._slot_base(4) == "dash"
    b.player_pos.update(0.0, 0.0)
    b.blink_cd = 0.0
    app.input.mouse_pos = (1200, 360)
    app.input.feed_event(pygame.event.Event(
        pygame.KEYDOWN, key=pygame.K_SPACE, scancode=pygame.KSCAN_SPACE, unicode=""))
    b._update_player(0.05, app.input)
    assert b._blink_hold is not None              # Space держит круг блинка
    app.input.feed_event(pygame.event.Event(
        pygame.KEYUP, key=pygame.K_SPACE, scancode=pygame.KSCAN_SPACE, unicode=""))
    b._update_player(0.05, app.input)
    assert b._blink_hold is None
    assert math.hypot(b.player_pos.x, b.player_pos.y) > 150  # прыжок состоялся


# ---------------------------------------------------------------------------
# День 3: шкафчики гардероба, магазин, drag-and-drop мышью
# ---------------------------------------------------------------------------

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


def _day3(app):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app)
    app.set_scene(d)
    d.first_meeting_done = True
    d._meeting_started = True
    d.rng = random.Random(1234)
    return d


def test_wardrobe_cells_exist_on_map_and_are_solid():
    from game.game.day3 import WARDROBE_CELLS, WARDROBE_TILE
    data = json.loads((asset("maps") / "Локация_Дня_3.json").read_text(encoding="utf-8"))
    for layer in data["layers"]:
        pass
    solid_layer = data["layers"][1]["tiles"]
    for (x, y) in WARDROBE_CELLS:
        assert solid_layer[y][x] == WARDROBE_TILE == 348
    assert data["tile_solid"]["348"] is True


def test_wardrobe_interaction_range_one_tile(app):
    from game.game.day3 import StoryDay3Scene
    near = StoryDay3Scene._wardrobe_near
    assert near(98.5, 71.5)          # клетка прямо под шкафчиком
    assert near(96.6, 70.5)          # вплотную слева (упершись в шкафчик)
    assert near(96.5, 69.5)          # диагональ — тоже один тайл
    assert not near(98.5, 73.5)      # двумя клетками ниже — уже далеко
    assert not near(95.5, 70.5)      # у лестницы, но до шкафчиков 2 тайла


def test_wardrobe_opens_with_e_at_lockers(app):
    d = _day3(app)
    d.px, d.py = 98.5, 71.5
    d.update(0.016, _MouseInp(pressed_keys=(pygame.KSCAN_E,)))
    assert d.phase == "wardrobe"


def _drag(app_scene, mode_update, from_rect, to_rect):
    press = _MouseInp(mouse=from_rect.center, pressed_mouse=(1,))
    mode_update(0.016, press)
    assert app_scene._drag is not None
    release = _MouseInp(mouse=to_rect.center, released_mouse=(1,))
    mode_update(0.016, release)
    assert app_scene._drag is None


def test_wardrobe_drag_swap_unequip_and_equip(app):
    d = _day3(app)
    d.px, d.py = 98.5, 71.5
    d.update(0.016, _MouseInp(pressed_keys=(pygame.KSCAN_E,)))
    assert d.phase == "wardrobe"
    lay = d._loadout_layout("wardrobe")

    # Перестановка рывка и блинка местами мышью.
    _drag(d, d._update_wardrobe, lay["ability_slots"][0], lay["ability_slots"][4])
    st = loadout_state(app.profile)
    assert st["ability_slots"][0] == "blink" and st["ability_slots"][4] == "dash"

    # Снять блинк в инвентарь (отпустить над областью инвентаря).
    lay = d._loadout_layout("wardrobe")
    _drag(d, d._update_wardrobe, lay["ability_slots"][0], lay["inventory_rect"])
    assert st["ability_slots"][0] is None and "blink" in inventory(st)

    # Надеть из инвентаря улучшение в пассивный слот.
    st["owned_upgrades"].append("vital_core")
    d._save_loadout()
    lay = d._loadout_layout("wardrobe")
    inv_rect = {iid: r for iid, r in lay["inventory"]}["vital_core"]
    _drag(d, d._update_wardrobe, inv_rect, lay["upgrade_slots"][2])
    assert st["upgrade_slots"][2] == "vital_core"

    # Всё пережило перезагрузку профиля.
    from game.core.save_manager import ProfileData
    again = ProfileData(path=app.profile.path)
    lst = again.data["loadout"]
    assert lst["ability_slots"][4] == "dash" and lst["ability_slots"][0] is None
    assert lst["upgrade_slots"][2] == "vital_core"


def test_shop_three_offers_persist_buy_and_reroll(app):
    d = _day3(app)
    initial_coins = 100000
    set_red_coin_balance(app.profile, initial_coins)
    d.coins = initial_coins
    d._open_shop()
    st = loadout_state(app.profile)
    offers_before = list(st["shop_offers"])
    assert len(offers_before) == 3 and all(offers_before)
    assert len(set(offers_before)) == 3

    # Витрина рисуется, цены и баланс — красными монетами.
    from game.ui.widgets import current_theme
    surf = pygame.Surface((1280, 720))
    d._draw_shop(surf, current_theme(app.settings))
    reds = sum(1 for y in range(720) for x in range(1280)
               if tuple(surf.get_at((x, y))[:3]) == COIN_RED)
    assert reds > 0

    # Покупка первой карточки списывает цену и пишет в профиль.
    price = item_by_id(offers_before[0])["price"]
    assert d._buy_offer(0) is True
    assert red_coin_balance(app.profile) == initial_coins - price
    assert d.coins == initial_coins - price
    assert offers_before[0] in inventory(st) or is_owned(st, offers_before[0])
    assert st["shop_offers"][0] is None

    # Реролл: ровно −SHOP_REROLL_COST, новые предложения валидны и не из купленного.
    bought = offers_before[0]
    assert d._reroll_shop() is True
    assert red_coin_balance(app.profile) == initial_coins - price - SHOP_REROLL_COST
    new_offers = [o for o in st["shop_offers"] if o]
    assert new_offers and bought not in new_offers
    assert all(not is_owned(st, o) for o in new_offers)


def test_shop_draw_survives_empty_inventory(app):
    d = _day3(app)
    st = loadout_state(app.profile)
    st["shop_offers"] = [None, None, None]
    d.phase = "shop"
    from game.ui.widgets import current_theme
    surf = pygame.Surface((1280, 720))
    d._draw_shop(surf, current_theme(app.settings))   # не падает на пустой витрине
    d._draw_wardrobe(surf, current_theme(app.settings))
