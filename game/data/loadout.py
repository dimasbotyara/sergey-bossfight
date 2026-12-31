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
  Активных слотов способностей — только 5: шестого, специально под
  «Подкоп» (или любую другую способность), нет и быть не должно —
  подкоп занимает один из этих пяти слотов наравне со всеми.
  Ульта «Форма фембоя» — всегда отдельно на F и сюда НЕ входит:
  её нельзя ни снять, ни заменить.
* **Улучшения — 5 пассивных слотов**: просто носят эффект, порядок
  внутри — для красоты и drag-and-drop перекладывания.

Стартовые (бесплатные) способности — те же пять, что были в игре раньше
(рывок/дуга/парир/щит/блинк в «родных» слотах): новый профиль играет
ровно как раньше. В магазине продаются их усиленные версии и улучшения.

Отдельно в витрине ВСЕГДА висит бесплатный подарок — «Подкоп Алексея
Навального» (`STARTER_FORCE_OFFER_ID`, база `dig`): его не выдают на старте,
карточка не смывается рероллом и пропадает из витрины только после того,
как игрок её заберёт (цена 0). «Щит-колючка» (щит отражает задетые снаряды
с уроном ÷3) и «Разрез маной» (дуга-вариант, не отражает, а бьёт Сергея
напрямую ⅘ урона мана-выстрела) — покупные варианты баз `shield` и `slash`.
Для парирования новых способностей нет: оно остаётся как есть.

Полный список новых способностей и улучшений (цены, редкости, иконки, механики,
точки интеграции в бой) записан в `docs/NEW_ABILITIES.md` — если контекст
диалога потеряется, реализовывать всё нужно оттуда.

Новые активные способности «Секундная пауза» (`time_stop`) и «Машина времени»
(`time_machine`) **не получают отдельных слотов и клавиш**: они ставятся в
любой из пяти слотов и нажимаются клавишей этого слота, как «Подкоп».

Иконки — тайлы kenney 1-bit pack по номерам из
`assets/kenney_1-bit-pack/tile_definitions.json` (поле `icon` = номер
тайла, который рисует `load_tile_icons()` прозрачным листом).
"""
from __future__ import annotations

import random

# Реролл трёх витринных предметов в магазине Навального.
SHOP_REROLL_COST = 1500
SHOP_OFFER_COUNT = 3
# Активных слотов способностей — ровно 5. Шестого слота специально под
# «Подкоп» нет и не должно быть: dig занимает один из этих пяти слотов.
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
ABILITY_BASES = ("dash", "slash", "parry", "shield", "blink", "dig",
                 "time_stop", "time_machine")
# «Подкоп Алексея Навального» — бесплатная способность-подарок: её НЕ выдают
# на старте, но она ВСЕГДА висит первой карточкой витрины магазина, пока
# игрок её не заберёт (реролл её не смывает — см. roll_shop_offers).
STARTER_FORCE_OFFER_ID = "navalniy_dig"
# Максимальная длительность нахождения в яме (параметр способности).
DIG_MAX_DURATION = 15.0
# База, для которой в магазине НЕ бывает новых способностей (парирование
# остаётся как есть — только стартовое).
PARITY_NEW_ABILITIES = ("parry",)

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
    # Бесплатный подарок витрины: на старте НЕ выдаётся, но всегда висит
    # первой карточкой магазина, пока игрок его не заберёт (реролл не
    # помогает). Забрать можно в любой момент — цена 0.
    # Важно: отдельной клавиши под подкоп нет (привязка G убрана из настроек
    # и ввода) — работает только клавиша слота, куда он надет. Описание
    # карточки намеренно короткое и неполное — так и задумано. Цена всегда
    # ровно 20 маны (см. do_dig в battle.py).
    dict(id=STARTER_FORCE_OFFER_ID, kind="ability", base="dig", starter=False,
         gift=True, price=0, icon=287,
         name="Подкоп Навального", short="Подкоп",
         desc="Земляной подкоп на 15 с: −80% урона, +3 HP/с, −2 маны/с; проходит сквозь Сергея.",
         params={"duration": DIG_MAX_DURATION, "cost_base": 20.0,
                 "cd": 50.0, "enter_time": 1.5, "dr_reduction": 0.8,
                 "regen_hp": 3.0, "mana_drain": 2.0, "pass_dps": 20.0}),
    # Покупные усиленные версии (по одной на базу).
    # ВАЖНО: для парирования (parry) новых покупных способностей НЕТ — по
    # просьбе автора оно остаётся как есть. Усиленная версия ниже — старая.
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
    # Щит-колючка: снаряды, задевшие щит, отлетают в Сергея, но урон
    # отражения делится на 3 и округляется до целого (не меньше 1).
    dict(id="thorn_shield", kind="ability", base="shield", starter=False, rarity="rare",
         price=9000, icon=186, name="Щит-колючка", short="Колючка",
         desc="Пока щит жив, задетые им снаряды летят обратно в Сергея с уроном ⅓ (округление).",
         params={"hp": 45.0, "duration": 3.5, "cost_base": 20.0,
                 "thorn": True, "thorn_div": 3}),
    # Заклинание стиля «дуга»: не отражает снаряды, а бьёт Сергея напрямую
    # уроном мана-выстрела ×0.8 (18 → 14), с эпичной анимацией замаха мечом.
    dict(id="mana_cleave", kind="ability", base="slash", starter=False, rarity="rare",
         price=11000, icon=326, name="Разрез маной", short="Разрез",
         desc="Взмах мечом: не отражает снаряды, а рубит Сергея на ⅘ урона мана-выстрела.",
         params={"cleave": True, "dmg_base": 14.4, "reach_mult": 1.1, "cd_mult": 0.9,
                 "cost_base": 2.5}),

    # --- Блок 1: варианты базовых способностей (docs/NEW_ABILITIES.md) -------
    # Рывок: 2 заряда с независимым откатом 2.2 с каждый.
    dict(id="double_dash", kind="ability", base="dash", starter=False, rarity="rare",
         price=9000, icon=40, name="Двойной рывок", short="2×рывок",
         desc="2 заряда рывка с независимым откатом ~2.2 с каждый.",
         params={"charges": 2, "charge_cd": 2.2}),
    # Старт рывка отталкивает босса и отражает ближайшие снаряды.
    dict(id="tornado_dash", kind="ability", base="dash", starter=False, rarity="rare",
         price=9000, icon=505, name="Рывок-торнадо", short="Торнадо",
         desc="Старт рывка отталкивает Сергея и отбрасывает ближайшие снаряды.",
         params={"tornado": True}),
    # Неуязвимость ×2 и полный игнор урона от лучей, пока идёт рывок.
    dict(id="laser_dash", kind="ability", base="dash", starter=False, rarity="common",
         price=3500, icon=188, name="Сквозь лазеры", short="Лазеры",
         desc="Неуязвимость ×2 и игнор урона от лучей, пока идёт рывок.",
         params={"iframe_mult": 2.0, "laser_immune": True}),
    # Дуга-веер на 360°, радиус чуть короче.
    dict(id="fan_slash", kind="ability", base="slash", starter=False, rarity="common",
         price=3500, icon=330, name="Дуга-веер 360°", short="Веер 360°",
         desc="Отражает снаряды со всех сторон, но радиус чуть короче.",
         params={"fan360": True, "reach_mult": 0.85}),
    # +1 HP за каждый второй отражённый снаряд.
    dict(id="vampire_slash", kind="ability", base="slash", starter=False, rarity="rare",
         price=8500, icon=131, name="Вампирская дуга", short="Вамп. дуга",
         desc="+1 HP за каждый второй отражённый дугой снаряд.",
         params={"vampire_every": 2}),
    # Реген маны ×1.3 под щитом, но пузырь всего 30 HP.
    dict(id="battery_shield", kind="ability", base="shield", starter=False, rarity="common",
         price=3200, icon=219, name="Щит-батарея", short="Батарея",
         desc="Реген маны ×1.3 под щитом, но пузырь всего на 30 HP.",
         params={"hp": 30.0, "duration": 3.5, "cost_base": 20.0, "battery": True}),
    # 20% поглощённого щитом урона возвращается в HP.
    dict(id="leech_shield", kind="ability", base="shield", starter=False, rarity="rare",
         price=8500, icon=417, name="Щит-пиявка", short="Пиявка",
         desc="20% поглощённого щитом урона возвращается в HP.",
         params={"hp": 45.0, "duration": 3.5, "cost_base": 20.0, "leech": 0.20}),
    # Второе нажатие в течение 2 с — возврат на точку старта.
    dict(id="return_blink", kind="ability", base="blink", starter=False, rarity="rare",
         price=9000, icon=528, name="Блинк-возврат", short="Возврат",
         desc="Второе нажатие в течение 2 с телепортирует обратно на точку старта.",
         params={"return_blink": True}),
    # Чем дольше держать клавишу, тем дальше и дешевле прыжок (до 380 px).
    dict(id="charge_blink", kind="ability", base="blink", starter=False, rarity="common",
         price=3500, icon=526, name="Блинк-зарядка", short="Зарядка",
         desc="Чем дольше держать клавишу, тем дальше прыжок (до 380 px) и дешевле.",
         params={"charge": True, "max_range": 380.0, "charge_time": 1.0}),
    # Не требует маны и восстанавливает 2% макс. маны при использовании.
    dict(id="secret_blink", kind="ability", base="blink", starter=False, rarity="epic",
         price=22000, icon=490, name="Тайный блинк", short="Тайный",
         desc="Не требует маны и восстанавливает 2% маны при использовании.",
         params={"secret": True, "cost_base": 0.0, "mana_restore_pct": 0.02}),

    # --- Блок 2: новые активные (без новых слотов и клавиш) -----------------
    dict(id="time_stop", kind="ability", base="time_stop", starter=False, rarity="rare",
         price=9500, icon=627, name="Секундная пауза", short="Пауза",
         desc="На 4 секунды все снаряды босса замедляются в 4 раза.",
         params={"duration": 4.0, "slow": 0.25, "cd": 40.0, "cost_base": 20.0}),
    dict(id="time_machine", kind="ability", base="time_machine", starter=False,
         rarity="legendary", price=60000, icon=1061, name="Машина времени",
         short="Машина",
         desc="Откат игрока на 1.5 с назад вместе с HP. Перезарядка 40 с.",
         params={"rewind": 1.5, "cd": 40.0, "cost_base": 0.0}),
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

    # --- Блок 3: пассивные улучшения (docs/NEW_ABILITIES.md) ----------------
    # Выживаемость
    dict(id="thick_skull", kind="upgrade", base=None, starter=False, rarity="common",
         price=3000, icon=34, name="Крепкая башка", short="Башка",
         desc="+30 к максимальному здоровью.",
         params={"max_hp_bonus": 30.0}),
    dict(id="thick_skin", kind="upgrade", base=None, starter=False, rarity="common",
         price=3200, icon=82, name="Толстая кожа", short="Кожа",
         desc="Входящий урон −10%.",
         params={"damage_taken_mult": 0.90}),
    dict(id="mana_accumulator", kind="upgrade", base=None, starter=False, rarity="common",
         price=3200, icon=193, name="Мана-аккумулятор", short="Аккумулятор",
         desc="+30 к максимальной мане.",
         params={"max_mana_bonus": 30.0}),
    dict(id="last_line", kind="upgrade", base=None, starter=False, rarity="rare",
         price=8500, icon=1069, name="Последний рубеж", short="Рубеж",
         desc="При HP < 30% входящий урон −30%.",
         params={"low_hp_dr": 0.30, "low_hp_threshold": 0.30}),
    dict(id="death_dash", kind="upgrade", base=None, starter=False, rarity="epic",
         price=28000, icon=139, name="Предсмертный рывок", short="Рывок+",
         desc="Смертельный удар даёт 3 с неуязвимости и ×2 урона вместо смерти.",
         params={"last_stand": True, "last_stand_dur": 3.0,
                 "last_stand_dmg_mult": 2.0}),
    dict(id="shield_healing", kind="upgrade", base=None, starter=False, rarity="rare",
         price=8000, icon=531, name="Лечение от щита", short="Щит+HP",
         desc="Пока щит активен, +2 HP/с.",
         params={"shield_heal_per_sec": 2.0}),
    # Урон и точность
    dict(id="vampiric_fang", kind="upgrade", base=None, starter=False, rarity="rare",
         price=9000, icon=620, name="Вампирский клык", short="Клык",
         desc="Лечит 0.5% от каждого удара по Сергею.",
         params={"boss_dmg_heal_pct": 0.005}),
    dict(id="mana_vampire", kind="upgrade", base=None, starter=False, rarity="rare",
         price=8500, icon=768, name="Мана-вампир", short="Манопир",
         desc="Каждое попадание по Сергею возвращает 0.6 маны.",
         params={"mana_on_hit": 0.6}),
    dict(id="critical_mana", kind="upgrade", base=None, starter=False, rarity="rare",
         price=9000, icon=1064, name="Критическая мана", short="Крит",
         desc="10% шанс крита ×1.5 по Сергею; цифра урона при крите красная.",
         params={"crit_chance": 0.10, "crit_mult": 1.5, "crit_red": True}),
    # Скорость, мана, откаты
    dict(id="turbo_boots", kind="upgrade", base=None, starter=False, rarity="common",
         price=3000, icon=89, name="Турбоботинки", short="Турбо",
         desc="Скорость бега +10%.",
         params={"move_speed_mult": 1.10}),
    dict(id="mana_turbine", kind="upgrade", base=None, starter=False, rarity="rare",
         price=9000, icon=574, name="Мана-турбина", short="Турбина",
         desc="Реген маны ×1.5.",
         params={"mana_regen_mult": 1.5}),
    dict(id="adrenaline", kind="upgrade", base=None, starter=False, rarity="epic",
         price=20000, icon=504, name="Адреналин", short="Адреналин",
         desc="При HP < 40%: скорость +25%, откаты способностей −20%.",
         params={"adrenaline": True, "adrenaline_hp_threshold": 0.40,
                 "adrenaline_speed_mult": 1.25, "adrenaline_cd_mult": 0.80}),
    dict(id="drunk_calculation", kind="upgrade", base=None, starter=False, rarity="rare",
         price=9000, icon=674, name="Нетрезвый расчёт", short="Расчёт",
         desc="При трезвости < 75% урон по Сергею +20%.",
         params={"drunk_dmg_mult": 1.20, "drunk_sobriety_threshold": 75.0}),
)

ABILITY_BY_ID = {a["id"]: a for a in ABILITIES}
UPGRADE_BY_ID = {u["id"]: u for u in UPGRADES}
ITEM_BY_ID = {**ABILITY_BY_ID, **UPGRADE_BY_ID}
STARTER_ABILITY_IDS = tuple(a["id"] for a in ABILITIES if a["starter"])
# Бесплатные подарки витрины («Подкоп Алексея Навального»): в профиль сами
# не попадают, но всегда висят на витрине магазина, пока их не заберут.
GIFT_ITEM_IDS = tuple(it["id"] for it in (*ABILITIES, *UPGRADES) if it.get("gift"))
# В магазине продаются только покупные предметы (усиленные способности и
# улучшения): стартовые способности есть у всех с рождения, подарки — даром.
PURCHASABLE_ITEMS = tuple(
    it for it in (*ABILITIES, *UPGRADES) if not it["starter"] and not it.get("gift"))
# Всё, что вообще может лежать на витрине: покупные предметы + подарки.
OFFERABLE_ITEM_IDS = tuple(
    [it["id"] for it in PURCHASABLE_ITEMS] + list(GIFT_ITEM_IDS))
DEFAULT_ABILITY_SLOTS = ["dash", "slash", "parry", "shield", "blink"]

# Боевые параметры баз по умолчанию (совпадают с историческими числами боя).
DEFAULT_ABILITY_PARAMS = {
    "dash": {"cd_mult": 1.0, "power_mult": 1.0, "iframe_mult": 1.0, "cost_base": 0.0,
             "charges": 1, "charge_cd": 2.2, "tornado": False, "laser_immune": False},
    "slash": {"cd_mult": 1.0, "reach_mult": 1.0, "dmg_mult": 1.0,
              "reflect_bonus": 0, "cost_base": 0.0, "cleave": False,
              "fan360": False, "vampire_every": 0},
    "parry": {"cd_mult": 1.0, "window_mult": 1.0, "reflect_bonus": 0,
              "dmg_mult": 1.0, "cost_base": 0.0},
    "shield": {"hp": 45.0, "duration": 3.5, "cost_base": 20.0,
               "thorn": False, "thorn_div": 3, "battery": False, "leech": 0.0},
    "blink": {"range_mult": 1.0, "cd_mult": 1.0, "cost_base": 12.0,
              "return_blink": False, "charge": False, "secret": False,
              "max_range": 380.0, "charge_time": 1.0, "mana_restore_pct": 0.0},
    "dig": {"duration": DIG_MAX_DURATION, "cost_base": 20.0, "cd": 50.0,
            "enter_time": 1.5, "dr_reduction": 0.8, "regen_hp": 3.0,
            "mana_drain": 2.0, "pass_dps": 20.0},
    "time_stop": {"duration": 4.0, "slow": 0.25, "cd": 40.0, "cost_base": 20.0},
    "time_machine": {"rewind": 1.5, "cd": 40.0, "cost_base": 0.0},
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
            if (isinstance(x, str) and x in ITEM_BY_ID and x in _OFFERABLE_IDS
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
# Что вообще может лежать на витрине: покупные предметы + бесплатный «Подкоп».
_OFFERABLE_IDS = frozenset(OFFERABLE_ITEM_IDS)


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

def _pinned_offer_id(state: dict) -> str | None:
    """Бесплатный «Подкоп» висит на витрине всегда, пока его не забрали."""
    item = ITEM_BY_ID.get(STARTER_FORCE_OFFER_ID)
    if item is None or is_owned(state, STARTER_FORCE_OFFER_ID):
        return None
    return STARTER_FORCE_OFFER_ID


def roll_shop_offers(state: dict, rng: random.Random | None = None) -> list:
    """Случайные 3 предмета витрины из ещё не купленных, с весами редкости.

    «Подкоп Алексея Навального» — бесплатный подарок — ВСЕГДА занимает
    первую карточку, пока не куплен: реролл его не смывает.
    """
    rng = rng or random.Random()
    offers: list = []
    pinned = _pinned_offer_id(state)
    if pinned:
        offers.append(pinned)
    pool = [it for it in PURCHASABLE_ITEMS if not is_owned(state, it["id"])]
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
    """Витрина из профиля; роллится один раз и дальше сохраняется как есть.

    Единственное исключение — бесплатный «Подкоп»: если старая витрина профиля
    его не показывает (или он потерялся при чистке), карточка возвращается в
    первый пустой слот, а если пустых нет — витрина переролливается целиком,
    чтобы подарок был виден игроку.
    """
    offers = state.get("shop_offers")
    if not isinstance(offers, list):
        return roll_shop_offers(state, rng)
    pinned = _pinned_offer_id(state)
    if pinned and pinned not in offers:
        if None in offers:
            offers = list(offers)
            offers[offers.index(None)] = pinned
            state["shop_offers"] = offers
        else:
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
    if item_id not in _OFFERABLE_IDS:
        return False, "Этого предмета нет в продаже"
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
    if not any(not is_owned(state, x) for x in OFFERABLE_ITEM_IDS):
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
        "max_mana_bonus": 0.0,
        "mana_regen_mult": 1.0,
        "move_speed_mult": 1.0,
        "boss_dmg_mult": 1.0,
        "damage_taken_mult": 1.0,
        "mana_cost_mult": 1.0,
        "regen_hp_per_sec": 0.0,
        "shield_heal_per_sec": 0.0,
        "low_hp_dr": 0.0,
        "low_hp_threshold": 0.30,
        "boss_dmg_heal_pct": 0.0,
        "mana_on_hit": 0.0,
        "crit_chance": 0.0,
        "crit_mult": 1.0,     # «Критическая мана» домножает на 1.5
        "crit_red": False,
        "drunk_dmg_mult": 1.0,
        "drunk_sobriety_threshold": 75.0,
        "adrenaline": False,
        "adrenaline_hp_threshold": 0.40,
        "adrenaline_speed_mult": 1.0,
        "adrenaline_cd_mult": 1.0,
        "last_stand": False,
        "last_stand_dur": 3.0,
        "last_stand_dmg_mult": 1.0,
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
            if isinstance(val, bool):
                # Булевы флаги пассивок (например, «Перо феникса»): ИЛИ.
                stats[key] = bool(stats.get(key, False)) or bool(val)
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
