# -*- coding: utf-8 -*-
"""Напитки шот-рулетки из оригинальной игры, откуда взята Фам Суль.

Переработка по ТЗ пользователя:
- Все рюмки на стойке выглядят ОДИНАКОВО: один спрайт `assets/drink/drink.png`
  (розовая рюмка с прозрачным фоном). Поэтому здесь НЕТ ни цветов жидкости, ни форм
  бокалов, ни льда/дыма, которые раньше позволяли (или мешали) угадывать напиток.
- Запахи полностью убраны: никаких `smell_*` текстов ни в данных, ни на экране.
- Игрок знает только МНОЖЕСТВО крепкостей (ABV), которые стоят на стойке в этом
  раунде (список сбоку в оверлее), но НЕ знает, в каком порядке они расставлены.
  Узнать крепкость конкретной рюмки можно трюком «Проверка» (розовое пламя + ABV
  над рюмкой) и картой греха «Гордыня».
- Набор напитков — ровно те 11, что в оригинальной игре:
    Хеллмаут (Hellmouth) 1, Хеллкила (Hellquila) 5, Вода (Water) −3,
    Хеллспиритус (Hellspirytus) 9, Люцифабсент (Lucifabsinthe) 1,
    Бельфемед (Belphemead) 1, Асморетто (Asmoretto) 1, Сатаводка (Satavodka) 5,
    Маммотрё (Mammotreau) 5, Левиавит (Leviavit) 5, Вельзебурбон (Beelzebourbon) 5.
"""
from __future__ import annotations

# Единственный спрайт рюмки для ВСИХ напитков (одинаковая картинка, честная прозрачность).
DRINK_SPRITE_NAME = "drink.png"

DRINKS: dict[str, dict] = {
    "hellmouth": {
        "id": "hellmouth",
        "name": "Хеллмаут",
        "orig": "Hellmouth",
        "abv": 1,
    },
    "hellquila": {
        "id": "hellquila",
        "name": "Хеллкила",
        "orig": "Hellquila",
        "abv": 5,
    },
    "water": {
        "id": "water",
        "name": "Вода",
        "orig": "Water",
        "abv": -3,
    },
    "hellspirytus": {
        "id": "hellspirytus",
        "name": "Хеллспиритус",
        "orig": "Hellspirytus",
        "abv": 9,
    },
    "lucifabsinthe": {
        "id": "lucifabsinthe",
        "name": "Люцифабсент",
        "orig": "Lucifabsinthe",
        "abv": 1,
    },
    "belphemead": {
        "id": "belphemead",
        "name": "Бельфемед",
        "orig": "Belphemead",
        "abv": 1,
    },
    "asmoretto": {
        "id": "asmoretto",
        "name": "Асморетто",
        "orig": "Asmoretto",
        "abv": 1,
    },
    "satavodka": {
        "id": "satavodka",
        "name": "Сатаводка",
        "orig": "Satavodka",
        "abv": 5,
    },
    "mammotreau": {
        "id": "mammotreau",
        "name": "Маммотрё",
        "orig": "Mammotreau",
        "abv": 5,
    },
    "leviavit": {
        "id": "leviavit",
        "name": "Левиавит",
        "orig": "Leviavit",
        "abv": 5,
    },
    "beelzebourbon": {
        "id": "beelzebourbon",
        "name": "Вельзебурбон",
        "orig": "Beelzebourbon",
        "abv": 5,
    },
}

DRINK_IDS = list(DRINKS)

# Все различные крепости, которые вообще встречаются в баре (для справки/сбоку).
ALL_ABVS: tuple[int, ...] = tuple(sorted({int(d["abv"]) for d in DRINKS.values()}))


def abvs_present(drink_ids) -> list[int]:
    """Отсортированный список РАЗНЫХ крепостей среди переданных id напитков.

    Именно этот список показывается игроку сбоку: какие ABV стоят на стойке,
    но БЕЗ порядка — какая рюмка какая, игрок не знает.
    """
    seen: list[int] = []
    for did in drink_ids:
        abv = int(DRINKS[did]["abv"])
        if abv not in seen:
            seen.append(abv)
    return sorted(seen)


# Как ABV превращается в единицы игрового опьянения и HP:
# Множитель 3.0 -> Water (-3) снижает шкалу игрока на 9, Hellmouth (1) даёт +3,
# Hellquila (5) даёт +15, Hellspirytus (9) даёт +27 единиц опьянения!
ABV_TO_PLAYER_DRUNK = 3.0

# Как ABV Фам Суль заполняет шкалу Фам Суль (её предел 40 единиц, чтобы 2–3 крепких набора переполняли):
# Вода (-3) её шкалу даже охлаждает на -6, ABV 1 -> +8.0, ABV 5 -> +22.4, ABV 9 -> +36.8 (огромный удар!):
def famsul_drink_gain(abv: float) -> float:
    if abv <= 0:
        return float(abv) * 2.0  # Вода (-3) даже охлаждает её шкалу на -6!
    return float(abv) * 3.6 + 4.4  # 1->8.0, 5->22.4, 9->36.8!


def player_intoxication_gain(abv: float) -> float:
    return float(abv) * ABV_TO_PLAYER_DRUNK


__all__ = [
    "DRINK_SPRITE_NAME",
    "DRINKS",
    "DRINK_IDS",
    "ALL_ABVS",
    "ABV_TO_PLAYER_DRUNK",
    "abvs_present",
    "famsul_drink_gain",
    "player_intoxication_gain",
]
