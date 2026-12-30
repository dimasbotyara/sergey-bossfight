# -*- coding: utf-8 -*-
"""
Система снаряжения (loadout): способности, улучшения, магазин и гардероб.

Игрок покупает предметы за красные монеты (`game/core/coin_rewards.py`) в
магазине Алексея Навального (День 3) и раскладывает их по слотам в гардеробе
(шкафчики в магазине). Всё это — чистое состояние в профиле
(`profile.data["loadout"]`), без pygame: бой читает отсюда итоговые статы
(`derive_stats`), а сцены Дня 3 — витрину и слоты.

## Экономика и цены

Сколько монет реально даёт бой (см. `coin_rewards.compute_coin_reward`):

* первый выход на 10% сноса HP Сергея — минимум 250 монет;
* дальше 25 монет за 1% × множитель сложности (1.25 на «Честном 67»):
  смерть на 50% — примерно 1400, первая победа на «Честном 67» — 4425;
* повторная победа платит 20% от прогресса + премию — около 1925;
* в среднем по всем пяти сложностям одна первая победа даёт ~4700 монет,
  повторная — ~2100 (вместе в среднем ~3400);
* вся земля сюжетного Дня 3 — лишь 115 монет.

Цены специально завышены под долгий гриндинг и привязаны к средней выплате
за победу: обычные (3000–3500) — примерно одна честная победа,
редкие (8000–9500) — 2–3 победы, эпические (20 000–28 000) — 5–8 побед,
а легендарное «Сердце фембоя» (60 000) — больше десятка побед подряд
(на «Прогулке» и того больше). Реролл витрины — 1500 монет
(`SHOP_REROLL_COST`): заметная трата, но не разорительная на фоне цен.

## Слоты

* **Способности — 5 слотов**, каждый привязан к действию настроек
  (`ABILITY_SLOT_ACTIONS`): рывок, дуга, парирование, щит, блинк.
  Любую способность можно переставить в любой слот (клавиша слота
  активирует именно её), заменить другой из инвентаря или снять.
  Ульта «Форма фембоя» — всегда отдельно на F и сюда НЕ входит:
  её нельзя ни снять, ни заменить.
* **Улучшения — 5 пассивных слотов**: просто носят эффект, порядок
  внутри — для красоты и drag-and-drop перекладывания.

Стартовые (бесплатные) способности — те же пять, что были в игре раньше
(рывок/дуга/парир/щит/блинк в «родных» слотах): новый профиль играет
ровно как раньше. В магазине продаются их усиленные версии и улучшения.

Иконки — тайлы kenney 1-bit pack по номерам из
`assets/kenney_1-bit-pack/tile_definitions.json` (поле `icon` = номер
тайла, который рисует `load_tile_icons()` прозрачным листом).
"""
from __future__ import annotations

import random

# Реролл трёх витринных предметов в магазине Навального.
SHOP_REROLL_COST = 1500
SHOP_OFFER_COUNT = 3
ABILITY_SLOT_COUNT = 5
UPGRADE_SLOT_COUNT = 5

# Действия настроек, соответствующие слотам способностей (порядок слотов).
ABILITY_SLOT_ACTIONS = ("dash", "slash", "parry", "shield", "blink")
# Человеческие подсказки клавиш, если бинд не прочитался (в UI предпочитаем
# реальный бинд из настроек; это только запасной вариант).
ABILITY_SLOT_FALLBACK_LABELS = {
    "dash": "Space/Shift", "slash": "ПКМ", "parry": "R",
    "shield": "Q", "blink": "E",
}
# База способности: какой боевой приём она выполняет, в какой бы слот ни
# попала. Покупные усиленные версии имеют ту же базу, что и стартовые.
ABILITY_BASES = ("dash", "slash", "parry", "shield", "blink")

RARITIES = {
    "common": {"label": "Обычная", "color": (148, 206, 164), "weight": 55},
    "rare": {"label": "Редкая", "color": (96, 168, 255), "weight": 30},
    "epic": {"label": "Эпическая", "color": (196, 128, 255), "weight": 12},
    "legendary": {"label": "Легендарная", "color": (255, 196, 64), "weight": 3},
}

# --- Каталог -----------------------------------------------------------------
# icon: номер тайла kenney 1-bit (см. tile_definitions.json, тип icon).
# params у способностей — боевые параметры базы (см. derive_stats).
ABILITIES = (
    # Стартовые бесплатные способности (были в игре всегда).
    dict(id="dash", kind="ability", base="dash", starter=True, rarity="common",
         price=0, icon=612, name="Рывок", short="Рывок",
         desc="Резкий рывок в сторону движения с короткой неуязвимостью.",
         params={}),
    dict(id="slash", kind="ability", base="slash", starter=True, rarity="common",
         price=0, icon=328, name="Дуга маны", short="Дуга",
         desc="Дуга перед собой: бьёт Сергея и отражает вражеские снаряды.",
         params={}),
    dict(id="parry", kind="ability", base="parry", starter=True, rarity="common",
         price=0, icon=185, name="Парирование", short="Парир",
         desc="Короткое окно: отражает снаряды и удар Сергея в упор.",
         params={}),
    dict(id="shield", kind="ability", base="shield", starter=True, rarity="common",
         price=0, icon=186, name="Пузырь-щит", short="Щит",
         desc="Пузырь на 45 HP поглощает входящий урон первым.",
         params={}),
    dict(id="blink", kind="ability", base="blink", starter=True, rarity="common",
         price=0, icon=527, name="Телепорт-подкол", short="Блинк",
         desc="Прыжок к курсору. Зажать — увидеть круг дальности, отпустить — прыгнуть.",
         params={}),
    # Покупные усиленные версии (по одной на базу).
    dict(id="shadow_dash", kind="ability", base="dash", starter=False, rarity="epic",
         price=22000, icon=39, name="Теневой рывок", short="Тень-рывок",
         desc="Рывок быстрее на 25%, перезарядка −30%, неуязвимость дольше.",
         params={"cd_mult": 0.70, "power_mult": 1.25, "iframe_mult": 1.5}),
    dict(id="storm_slash", kind="ability", base="slash", starter=False, rarity="rare",
         price=8500, icon=375, name="Дуга шторма", short="Шторм",
         desc="Дуга на 25% шире и длиннее, урон +30%, отражает на 1 снаряд больше.",
         params={"reach_mult": 1.25, "dmg_mult": 1.30, "reflect_bonus": 1}),
    dict(id="mirror_parry", kind="ability", base="parry", starter=False, rarity="rare",
         price=9000, icon=233, name="Зеркальный парир", short="Зеркало",
         desc="Окно парирования +50%, перезарядка −20%, отражений на 1 больше.",
         params={"window_mult": 1.5, "cd_mult": 0.8, "reflect_bonus": 1, "dmg_mult": 1.2}),
    dict(id="royal_shield", kind="ability", base="shield", starter=False, rarity="epic",
         price=24000, icon=235, name="Королевский щит", short="Кор. щит",
         desc="Пузырь на 80 HP и 5 секунд, стоит 16 маны вместо 20.",
         params={"hp": 80.0, "duration": 5.0, "cost_base": 16.0}),
    dict(id="phase_blink", kind="ability", base="blink", starter=False, rarity="epic",
         price=26000, icon=218, name="Фазовый прыжок", short="Фаза",
         desc="Дальность блинка 230 → 310, перезарядка 3.6 → 2.4 c, стоит 9 маны.",
         params={"range_mult": 310.0 / 230.0, "cd_mult": 2.4 / 3.6, "cost_base": 9.0}),
)

UPGRADES = (
    dict(id="vital_core", kind="upgrade", base=None, starter=False, rarity="common",
         price=3000, icon=529, name="Живучее ядро", short="Ядро",
         desc="+20 к максимальному здоровью (140 → 160).",
         params={"max_hp_bonus": 20.0}),
    dict(id="mana_spring", kind="upgrade", base=None, starter=False, rarity="common",
         price=3500, icon=574, name="Мана-источник", short="Источник",
         desc="Мана регенерирует на 50% быстрее пассивно.",
         params={"mana_regen_mult": 1.5}),
    dict(id="swift_boots", kind="upgrade", base=None, starter=False, rarity="common",
         price=3000, icon=88, name="Быстрые ботинки", short="Ботинки",
         desc="Скорость бега +12%.",
         params={"move_speed_mult": 1.12}),
    dict(id="sharp_mana", kind="upgrade", base=None, starter=False, rarity="rare",
         price=8000, icon=326, name="Острое мана-лезвие", short="Лезвие",
         desc="+20% к урону по Сергею от игрока.",
         params={"boss_dmg_mult": 1.20}),
    dict(id="mirror_armor", kind="upgrade", base=None, starter=False, rarity="rare",
         price=9500, icon=184, name="Зеркальная броня", short="Броня",
         desc="Входящий урон −15%.",
         params={"damage_taken_mult": 0.85}),
    dict(id="regen_heart", kind="upgrade", base=None, starter=False, rarity="rare",
         price=8500, icon=530, name="Тёплое сердце", short="Сердце",
         desc="Восстанавливает 1 HP в секунду (не выше максимума).",
         params={"regen_hp_per_sec": 1.0}),
    dict(id="mana_efficiency", kind="upgrade", base=None, starter=False, rarity="rare",
         price=8000, icon=768, name="Руна экономии", short="Руна",
         desc="Все способности стоят на 20% меньше маны.",
         params={"mana_cost_mult": 0.8}),
    dict(id="boss_bane", kind="upgrade", base=None, starter=False, rarity="epic",
         price=20000, icon=577, name="Проклятие босса", short="Проклятие",
         desc="+35% к урону по Сергею от игрока.",
         params={"boss_dmg_mult": 1.35}),
    dict(id="phoenix_feather", kind="upgrade", base=None, starter=False, rarity="epic",
         price=28000, icon=575, name="Перо феникса", short="Феникс",
         desc="Один раз за бой: смертельный удар вместо смерти воскрешает с 30% HP.",
         params={"phoenix": True}),
    dict(id="femboy_heart", kind="upgrade", base=None, starter=False, rarity="legendary",
         price=60000, icon=770, name="Сердце фембоя", short="Сердце+",
         desc="Форма фембоя длится на 6 секунд дольше, ульт перезаряжается на 20% быстрее.",
         params={"femboy_duration_bonus": 6.0, "ult_cd_mult": 0.8}),
)

ABILITY_BY_ID = {a["id"]: a for a in ABILITIES}
UPGRADE_BY_ID = {u["id"]: u for u in UPGRADES}
ITEM_BY_ID = {**ABILITY_BY_ID, **UPGRADE_BY_ID}
STARTER_ABILITY_IDS = tuple(a["id"] for a in ABILITIES if a["starter"])
# В магазине продаются только покупные предметы (усиленные способности и
# улучшения): стартовые способности есть у всех с рождения.
PURCHASABLE_ITEMS = tuple(
    it for it in (*ABILITIES, *UPGRADES) if not it["starter"])
DEFAULT_ABILITY_SLOTS = ["dash", "slash", "parry", "shield", "blink"]

# Боевые параметры баз по умолчанию (совпадают с историческими числами боя).
DEFAULT_ABILITY_PARAMS = {
    "dash": {"cd_mult": 1.0, "power_mult": 1.0, "iframe_mult": 1.0, "cost_base": 0.0},
    "slash": {"cd_mult": 1.0, "reach_mult": 1.0, "dmg_mult": 1.0,
              "reflect_bonus": 0, "cost_base": 0.0},
    "parry": {"cd_mult": 1.0, "window_mult": 1.0, "reflect_bonus": 0,
              "dmg_mult": 1.0, "cost_base": 0.0},
    "shield": {"hp": 45.0, "duration": 3.5, "cost_base": 20.0},
    "blink": {"range_mult": 1.0, "cd_mult": 1.0, "cost_base": 12.0},
}


def item_by_id(item_id) -> dict | None:
    if not isinstance(item_id, str):
        return None
    return ITEM_BY_ID.get(item_id)


def _clean_id_list(raw, valid: dict) -> list[str]:
    out: list[str] = []
    if isinstance(raw, list):
        for x in raw:
            if isinstance(x, str) and x in valid and x not in out:
                out.append(x)
    return out


def _clean_slots(raw, owned: set[str], valid: dict, size: int) -> list:
    out: list = [None] * size
    if isinstance(raw, list):
        for i, x in enumerate(raw[:size]):
            if isinstance(x, str) and x in valid and x in owned and x not in out:
                out[i] = x
    return out


def sanitize_loadout_state(raw) -> dict:
    """Приводит сохранённое содержимое гардероба к целому виду при любом мусоре."""
    fresh = {
        "owned_abilities": list(STARTER_ABILITY_IDS),
        "owned_upgrades": [],
        "ability_slots": list(DEFAULT_ABILITY_SLOTS),
        "upgrade_slots": [None] * UPGRADE_SLOT_COUNT,
        # None — витрина ещё ни разу не роллилась; список из трёх (id|None) —
        # актуальные предложения магазина (None = куплено/пусто).
        "shop_offers": None,
        "shop_rerolls": 0,
        "purchases": 0,
    }
    if not isinstance(raw, dict):
        return fresh

    owned_abilities = list(STARTER_ABILITY_IDS)
    for x in _clean_id_list(raw.get("owned_abilities"), ABILITY_BY_ID):
        if x not in owned_abilities:
            owned_abilities.append(x)
    fresh["owned_abilities"] = owned_abilities
    fresh["owned_upgrades"] = _clean_id_list(raw.get("owned_upgrades"), UPGRADE_BY_ID)

    if isinstance(raw.get("ability_slots"), list):
        fresh["ability_slots"] = _clean_slots(
            raw.get("ability_slots"), set(owned_abilities), ABILITY_BY_ID,
            ABILITY_SLOT_COUNT)
    if isinstance(raw.get("upgrade_slots"), list):
        fresh["upgrade_slots"] = _clean_slots(
            raw.get("upgrade_slots"), set(fresh["owned_upgrades"]), UPGRADE_BY_ID,
            UPGRADE_SLOT_COUNT)

    offers = raw.get("shop_offers")
    if isinstance(offers, list):
        owned_all = set(owned_abilities) | set(fresh["owned_upgrades"])
        clean: list = []
        for x in offers[:SHOP_OFFER_COUNT]:
            if (isinstance(x, str) and x in ITEM_BY_ID and x in _PURCHASABLE_IDS
                    and x not in owned_all and x not in clean):
                clean.append(x)
            else:
                clean.append(None)
        while len(clean) < SHOP_OFFER_COUNT:
            clean.append(None)
        fresh["shop_offers"] = clean

    for key in ("shop_rerolls", "purchases"):
        try:
            fresh[key] = max(0, int(float(raw.get(key, 0))))
        except (TypeError, ValueError, OverflowError):
            fresh[key] = 0
    return fresh


_PURCHASABLE_IDS = frozenset(it["id"] for it in PURCHASABLE_ITEMS)


def loadout_state(profile) -> dict:
    """Живое состояние гардероба в профиле (создаётся при первом обращении)."""
    data = getattr(profile, "data", None)
    if not isinstance(data, dict):
        return sanitize_loadout_state(None)
    state = data.get("loadout")
    if not isinstance(state, dict) or any(
            k not in state for k in
            ("owned_abilities", "owned_upgrades", "ability_slots",
             "upgrade_slots", "shop_offers")):
        state = sanitize_loadout_state(state if isinstance(state, dict) else None)
        data["loadout"] = state
    return state


def _save(profile, save: bool = True) -> None:
    if save and profile is not None and hasattr(profile, "save"):
        try:
            profile.save()
        except Exception:
            pass


def is_owned(state: dict, item_id: str) -> bool:
    return (item_id in (state.get("owned_abilities") or [])
            or item_id in (state.get("owned_upgrades") or []))


def ability_inventory(state: dict) -> list[str]:
    """Купленные способности, не стоящие ни в одном слоте (порядок каталога)."""
    equipped = {x for x in (state.get("ability_slots") or []) if x}
    return [a["id"] for a in ABILITIES
            if a["id"] in (state.get("owned_abilities") or []) and a["id"] not in equipped]


def upgrade_inventory(state: dict) -> list[str]:
    equipped = {x for x in (state.get("upgrade_slots") or []) if x}
    return [u["id"] for u in UPGRADES
            if u["id"] in (state.get("owned_upgrades") or []) and u["id"] not in equipped]


def inventory(state: dict) -> list[str]:
    return ability_inventory(state) + upgrade_inventory(state)


# ---------------------------------------------------------------------------
# Магазин: три случайных предмета и реролл
# ---------------------------------------------------------------------------

def roll_shop_offers(state: dict, rng: random.Random | None = None) -> list:
    """Случайные 3 предмета витрины из ещё не купленных, с весами редкости."""
    rng = rng or random.Random()
    pool = [it for it in PURCHASABLE_ITEMS if not is_owned(state, it["id"])]
    offers: list = []
    while pool and len(offers) < SHOP_OFFER_COUNT:
        weights = [RARITIES[it["rarity"]]["weight"] for it in pool]
        pick = rng.choices(pool, weights=weights, k=1)[0]
        offers.append(pick["id"])
        pool.remove(pick)
    while len(offers) < SHOP_OFFER_COUNT:
        offers.append(None)
    state["shop_offers"] = offers
    return offers


def ensure_shop_offers(state: dict, rng: random.Random | None = None) -> list:
    """Витрина из профиля; роллится один раз и дальше сохраняется как есть."""
    offers = state.get("shop_offers")
    if not isinstance(offers, list):
        return roll_shop_offers(state, rng)
    return offers


def buy_shop_offer(profile, index: int) -> tuple[bool, str]:
    """Купить предмет витрины по индексу 0..2. (успех, сообщение)."""
    from game.core.coin_rewards import spend_red_coins

    state = loadout_state(profile)
    offers = state.get("shop_offers")
    if not isinstance(offers, list) or not (0 <= int(index) < len(offers)):
        return False, "Витрина пуста"
    item_id = offers[index]
    item = item_by_id(item_id)
    if item is None:
        return False, "Этот предмет уже куплен"
    price = int(item["price"])
    if not spend_red_coins(profile, price, save=False):
        return False, f"Не хватает монет: нужно {price}"
    owned_key = "owned_abilities" if item["kind"] == "ability" else "owned_upgrades"
    owned = state.setdefault(owned_key, [])
    if item["id"] not in owned:
        owned.append(item["id"])
    offers[index] = None
    state["purchases"] = int(state.get("purchases", 0)) + 1
    _save(profile)
    return True, f"Куплено: {item['name']}"


def reroll_shop_offers(profile, rng: random.Random | None = None) -> tuple[bool, str]:
    """Реролл витрины за SHOP_REROLL_COST красных монет."""
    from game.core.coin_rewards import spend_red_coins

    state = loadout_state(profile)
    if not any(not is_owned(state, it["id"]) for it in PURCHASABLE_ITEMS):
        return False, "Всё уже куплено — рероллить нечего"
    if not spend_red_coins(profile, SHOP_REROLL_COST, save=False):
        return False, f"Реролл стоит {SHOP_REROLL_COST} монет"
    roll_shop_offers(state, rng)
    state["shop_rerolls"] = int(state.get("shop_rerolls", 0)) + 1
    _save(profile)
    return True, "Витрина обновлена"


# ---------------------------------------------------------------------------
# Перекладывание drag-and-drop (чистая логика, без UI)
# ---------------------------------------------------------------------------

def _slots_key(kind: str) -> str:
    return "ability_slots" if kind == "ability" else "upgrade_slots"


def equip_item(state: dict, kind: str, item_id: str, slot: int) -> bool:
    """Поставить предмет в слот.

    Если предмет уже стоит в другом слоте — слоты меняются местами; если в
    целевом слоте что-то было — оно возвращается в инвентарь. Так одним
    движением делается и замена, и перестановка.
    """
    item = item_by_id(item_id)
    if item is None or item["kind"] != kind:
        return False
    slots = state.get(_slots_key(kind))
    if not isinstance(slots, list) or not (0 <= int(slot) < len(slots)):
        return False
    slot = int(slot)
    owned_key = "owned_abilities" if kind == "ability" else "owned_upgrades"
    if item_id not in (state.get(owned_key) or []):
        return False
    if item_id in slots:
        other = slots.index(item_id)
        slots[other], slots[slot] = slots[slot], item_id
    else:
        slots[slot] = item_id
    return True


def unequip_item(state: dict, kind: str, slot: int) -> bool:
    slots = state.get(_slots_key(kind))
    if not isinstance(slots, list) or not (0 <= int(slot) < len(slots)):
        return False
    if slots[int(slot)] is None:
        return False
    slots[int(slot)] = None
    return True


def drop_item(state: dict, kind: str, item_id: str, from_slot,
              to_slot) -> bool:
    """Завершить перетаскивание.

    `to_slot` — номер слота того же вида или строка ``"inventory"``
    (снять в инвентарь); ``None`` — отмена (ничего не меняется).
    """
    if to_slot is None:
        return False
    if to_slot == "inventory":
        if from_slot is None:
            return False  # и так в инвентаре — просто отмена
        return unequip_item(state, kind, int(from_slot))
    return equip_item(state, kind, item_id, int(to_slot))


# ---------------------------------------------------------------------------
# Итоговые характеристики для боя
# ---------------------------------------------------------------------------

def derive_stats(state: dict) -> dict:
    """Свернуть надетое снаряжение в боевые модификаторы.

    * ``*_mult`` улучшения перемножаются, бонусы складываются;
    * для каждой базы способности берутся параметры лучшей надетой версии
      (усиленная версия бьёт стартовую, если надеты обе).
    """
    stats = {
        "max_hp_bonus": 0.0,
        "mana_regen_mult": 1.0,
        "move_speed_mult": 1.0,
        "boss_dmg_mult": 1.0,
        "damage_taken_mult": 1.0,
        "mana_cost_mult": 1.0,
        "regen_hp_per_sec": 0.0,
        "phoenix": False,
        "femboy_duration_bonus": 0.0,
        "ult_cd_mult": 1.0,
        "ability_params": {b: dict(p) for b, p in DEFAULT_ABILITY_PARAMS.items()},
    }
    for uid in state.get("upgrade_slots") or []:
        up = UPGRADE_BY_ID.get(uid) if isinstance(uid, str) else None
        if up is None:
            continue
        for key, val in (up.get("params") or {}).items():
            if key == "phoenix":
                stats["phoenix"] = bool(val)
            elif key.endswith("_mult"):
                stats[key] = float(stats.get(key, 1.0)) * float(val)
            else:
                stats[key] = float(stats.get(key, 0.0)) + float(val)

    # Лучшая надетая версия каждой базы: покупная (не starter) важнее стартовой.
    best: dict[str, dict] = {}
    for aid in state.get("ability_slots") or []:
        ab = ABILITY_BY_ID.get(aid) if isinstance(aid, str) else None
        if ab is None:
            continue
        rank = 0 if ab["starter"] else 1
        if ab["base"] not in best or rank > best[ab["base"]][0]:
            best[ab["base"]] = (rank, ab)
    for base, (_rank, ab) in best.items():
        merged = dict(DEFAULT_ABILITY_PARAMS[base])
        merged.update(ab.get("params") or {})
        stats["ability_params"][base] = merged
    return stats
