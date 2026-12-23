"""Единая шкала трезвости Фам Суль и пороги её эффектов."""
from game.core.config import MODE_FAMSUL


def sobriety(mode, drunk):
    return max(0.0, min(100.0, 100.0 - float(drunk))) if mode == MODE_FAMSUL else 100.0


def required_drinks(value):
    if value <= 25:
        return 5
    if value <= 35:
        return 3
    if value <= 65:
        return 2
    return 1


def mana_surcharge(value):
    return 3.0 if value <= 60 else 0.0


# Отключачка: трезвость рухнула в 0 — у игрока есть ещё BLACKOUT_GRACE секунд
# в бою (передвижение замедлено на 70%: скорость × BLACKOUT_SLOW_MULT), потом он
# отключается. Успей за это время добить босса — и смерть отменяется.
BLACKOUT_GRACE = 10.0
BLACKOUT_SLOW_MULT = 0.3
