# -*- coding: utf-8 -*-
"""Шот-рулетка по мотивам Drunken Goddess Reflux — ЧИСТАЯ ЛОГИКА без pygame.

Переработка по ТЗ пользователя (все рюмки теперь одинаковые, как в оригинальной игре):
- На стойке стоят ТРИ РАЗНЫХ напитка из набора оригинальной игры (`game/data/drink_data.py`,
  11 напитков: Вода −3 ABV; Хеллмаут/Люцифабсент/Бельфемед/Асморетто — по 1 ABV;
  Хеллкила/Сатаводка/Маммотрё/Левиавит/Вельзебурбон — по 5 ABV; Хеллспиритус — 9 ABV).
- Никаких цветов жидкости, форм бокалов и ЗАПАХОВ больше нет: все рюмки рисуются одним
  спрайтом `assets/drink/drink.png`, поэтому угадать напиток «на глаз» нельзя.
- Игроку сбоку показывают только МНОЖЕСТВО крепкостей на стойке (`present_abvs()`),
  без порядка: какая рюмка слева/средняя/справа — неизвестно. Остальное — трюк
  «Проверка» (см. ниже), карты грехов и везение (чистый угадай ≈ 1/3).
- Лимита времени у раунда НЕТ: `update()` никогда не фиксирует выбор сам
  (раньше было 28 секунд — убрано по ТЗ «некуда спешить»).
- Трюк «Проверка» (`check`): как в оригинальной игре. На каждый новый набор рюмок
  игрок получает 1 карту проверки, а в редких случаях — сразу 2
  (`CHECK_DOUBLE_CHANCE`). Непотраченные карты КОПЯТСЯ между наборами внутри одного
  визита в бар (и между визитами в одном бою — баланс лежит на `BattleScene`,
  сброс — при смерти в бою). Суть: игрок кликает трюк, потом кликает рюмку —
  рюмка поджигается розовым пламенем и над ней показывается её крепкость
  (`use_check_trick(slot)`, флаг `checked` и `revealed` на бокале).
- Кнопка **Change** в раунде: первый раз перемешивает положение рюмок на стойке **БЕСПЛАТНО**
  (пометки/проверки и предварительно выпитые стаканы едут вместе со своими стаканами!),
  следующие Change стоят +4 единицы опьянения игроку за лишнюю суету. **Lock In** подтверждает
  выбор выбранной рюмки.
- Игрок выпивает ВЫБРАННУЮ им рюмку: вода лечит и восстанавливает трезвость.
  **Фам Суль выпивает ОСТАВШИЕСЯ НЕВЫПИТЫЕ ДВЕ рюмки** в свою шкалу опьянения (диапазон **0..40**).
  Переполнение её шкалы (>= 40) **оглушает и бьёт ТОЛЬКО Сергея** (игрок от этого не страдает!).
- Семь карт грехов (`SIN_CARDS`) имеют реальные игровые эффекты на шкалы, HP Сергея и знание игрока
  (у «Зависти» и «Лености» смысл обновлён под мир без запахов и без таймера).

Файл полностью независим от pygame и подходит для прямого юнит-тестирования.
"""
from __future__ import annotations

import math
import random

from game.data.drink_data import (
    DRINKS,
    DRINK_IDS,
    abvs_present,
    famsul_drink_gain,
    player_intoxication_gain,
)

FAMSUL_DRUNK_MAX = 40.0
PLAYER_DRUNK_MAX = 100.0
# Лимита времени больше НЕТ (по ТЗ): раунд ждёт, пока игрок сам выпьет рюмку.
DEFAULT_ROUND_SECONDS: float | None = None
CHANGE_EXTRA_COST_DRUNK = 4.0
REFERENCE_DRINKS: tuple[str, ...] = tuple(DRINK_IDS)

# ---------------------------------------------------------------------------
# Трюк «Проверка» (Check) — как в оригинальной игре, пока только один трюк.
# ---------------------------------------------------------------------------
CHECK_TRICK_ID = "check"
# Редкий шанс получить сразу ДВЕ карты проверки вместо одной на новый набор рюмок:
CHECK_DOUBLE_CHANCE = 0.15

TRICK_CARDS: list[dict] = [
    {
        "id": CHECK_TRICK_ID,
        "name": "Проверка",
        "orig": "Check",
        "color": (255, 110, 199),  # розовое пламя проверки
        "emote": "judging",
        "desc": "Кликни трюк, потом кликни рюмку: она вспыхнет розовым пламенем и покажет свою крепость (ABV).",
        "short": "Розовое пламя покажет крепость выбранной рюмки",
    },
]
TRICK_MAP: dict[str, dict] = {c["id"]: c for c in TRICK_CARDS}


def roll_check_cards_granted(rng: random.Random) -> int:
    """Сколько карт «Проверка» выдаётся на новый набор рюмок: обычно 1, редко (15%) — 2."""
    return 2 if rng.random() < CHECK_DOUBLE_CHANCE else 1


SIN_CARDS: list[dict] = [
    {
        "id": "pride",
        "num": 1,
        "name": "Гордыня",
        "orig": "Pride",
        "color": (236, 196, 82),
        "emote": "rizz",
        "desc": "Раскрывает истинный ABV выбранной рюмки.",
        "short": "Показать настоящий ABV выбранной рюмки",
    },
    {
        "id": "lust",
        "num": 2,
        "name": "Похоть",
        "orig": "Lust",
        "color": (244, 116, 186),
        "emote": "kiss",
        "desc": "Фам Суль краснеет и пригубливает: её шкала опьянения растёт на +9 сразу.",
        "short": "Фам Суль +9 к шкале опьянения сразу",
    },
    {
        "id": "greed",
        "num": 3,
        "name": "Жадность",
        "orig": "Greed",
        "color": (240, 214, 66),
        "emote": "greedy",
        "desc": "Вода снимает вдвое больше опьянения и даёт дополнительные +14 HP.",
        "short": "Вода ×2 и лечение +14 HP",
    },
    {
        "id": "envy",
        "num": 4,
        "name": "Зависть",
        "orig": "Envy",
        "color": (104, 224, 124),
        "emote": "judging",
        "desc": "Красной рамкой отмечает самую крепкую рюмку на стойке.",
        "short": "Метка самой крепкой рюмки",
    },
    {
        "id": "gluttony",
        "num": 5,
        "name": "Чревоугодие",
        "orig": "Gluttony",
        "color": (232, 130, 64),
        "emote": "gross",
        "desc": "Фам Суль хватает случайный стакан со стойки прямо сейчас! На Lock In этот стакан уже пустой.",
        "short": "Фам Суль залпом пьёт случайный бокал сразу",
    },
    {
        "id": "wrath",
        "num": 6,
        "name": "Гнев",
        "orig": "Wrath",
        "color": (244, 74, 86),
        "emote": "VERYangry",
        "desc": "Наносит Сергею 40 чистого урона (событие `sergey_damage` для боя).",
        "short": "Сергею −40 HP",
    },
    {
        "id": "sloth",
        "num": 7,
        "name": "Леность",
        "orig": "Sloth",
        "color": (154, 146, 246),
        "emote": "sleepy",
        "desc": "Следующий Change в этом раунде снова бесплатный (таймера у раунда больше нет — спешить некуда).",
        "short": "Следующий Change снова бесплатно",
    },
]

SIN_MAP: dict[str, dict] = {c["id"]: c for c in SIN_CARDS}


class RouletteRound:
    """Один набор из трёх рюмок шот-рулетки. Чистая логика, никаких графических зависимостей.

    `glasses` — список из 3 словарей (слева направо, позиции `slot` = 0, 1, 2). У каждого:
      * `drink_id` — настоящий id напитка В БОКАЛЕ;
      * `abv` — настоящий `abv` (`-3`, `1`, `5` или `9`);
      * `revealed` — раскрыт ли игроку истинный ABV (трюк «Проверка» или карта «Гордыня»);
      * `checked` — проверена ли именно трюком «Проверка» (розовое пламя над рюмкой рисует оверлей);
      * `pre_drunk` — True, если Фам Суль уже выпила этот бокал досрочно («Чревоугодие»).
    Все рюмки выглядят одинаково, поэтому никаких цветов/форм/запахов в словаре нет и не будет.

    Карты проверки (`check_cards`): конструктор выдаёт на этот набор 1 карту (редко 2 —
    `CHECK_DOUBLE_CHANCE`) ПЛЮС переносимый остаток `check_cards=...`; `deal()`
    баланс НЕ трогает (перераздача того же набора внутри раунда карты не печатает).
    """

    def __init__(
        self,
        rng: random.Random | None = None,
        player_drunk: float = 0.0,
        famsul_drunk: float = 0.0,
        duration: float | None = DEFAULT_ROUND_SECONDS,
        forced_shuffled: bool | None = None,
        fixed_ids: tuple[str, str, str] | list[str] | None = None,
        strong_bias: bool = False,
        check_cards: int = 0,
        grant_check_cards: bool = True,
    ) -> None:
        self.rng = rng if rng is not None else random.Random()
        self.strong_bias = strong_bias
        self.player_drunk = float(max(0.0, min(PLAYER_DRUNK_MAX, player_drunk)))
        self.famsul_drunk = float(max(0.0, min(FAMSUL_DRUNK_MAX, famsul_drunk)))
        # Лимита времени нет: duration=None -> бесконечность, update() выбор сам не фиксирует.
        self.duration = math.inf if duration is None else float(duration)
        self.time_left = self.duration
        self.selected = 1

        self.changes_used = 0
        self.free_changes_left = 1
        self.locked = False
        self.lock_reason: str | None = None
        self.chosen_slot: int | None = None
        self.last_result: dict | None = None

        self.used_sins: set[str] = set()
        self.envy_revealed = False
        self.marked_danger: set[int] = set()
        self.greed_active = False
        self.events: list[dict] = []
        self.log: list[str] = []
        self._overflow_emitted = False

        # Совместимость со старым API: этикеток запахов больше нет, всегда False.
        self.labels_shuffled = False
        # Карты трюка «Проверка»: переносимый остаток + выдача за этот набор.
        self.check_cards = max(0, int(check_cards)) + (roll_check_cards_granted(self.rng) if grant_check_cards else 0)
        self.glasses: list[dict] = []
        self.deal(forced_shuffled=forced_shuffled, fixed_ids=fixed_ids)

    # Алиас баланса карт проверки (тот же счётчик, удобное второе имя).
    @property
    def check_trick_cards(self) -> int:
        return self.check_cards

    @check_trick_cards.setter
    def check_trick_cards(self, value: int) -> None:
        self.check_cards = max(0, int(value))

    # ------------------------------------------------------------------
    def deal(self, forced_shuffled: bool | None = None, fixed_ids=None) -> None:
        """Раздаёт 3 РАЗНЫХ напитка. `forced_shuffled` принят для совместимости и игнорируется:
        запахов/этикеток больше нет, перепутывать нечего."""
        if fixed_ids is not None:
            ids = list(fixed_ids)
            if len(ids) != 3 or len(set(ids)) != 3 or any(i not in DRINKS for i in ids):
                raise ValueError("Для раунда нужно ровно 3 разных валидных id напитков")
        elif self.strong_bias:
            pool = list(DRINK_IDS)
            ids = []
            for _ in range(3):
                weights = [4.0 if DRINKS[k]["abv"] >= 5 else 1.0 for k in pool]
                chosen = self.rng.choices(pool, weights=weights, k=1)[0]
                ids.append(chosen)
                pool.remove(chosen)
        else:
            ids = self.rng.sample(DRINK_IDS, 3)
        self.rng.shuffle(ids)

        self.labels_shuffled = False
        self.glasses = []
        for slot, real_id in enumerate(ids):
            d = DRINKS[real_id]
            self.glasses.append({
                "slot": slot,
                "drink_id": real_id,                # Настоящее содержимое бокала
                "abv": int(d["abv"]),               # Настоящий ABV: -3, 1, 5 или 9
                "revealed": False,
                "checked": False,
                "pre_drunk": False,
            })
        self.marked_danger.clear()
        self.log.append("Раздача: три одинаковые рюмки. Какая крепкость где — неизвестно.")

    @property
    def revealed_abv(self) -> set[int]:
        """Множество ТЕКУЩИХ слотов, чей истинный ABV раскрыт игроку."""
        return {int(i) for i, g in enumerate(self.glasses) if g.get("revealed")}

    @property
    def checked_slots(self) -> set[int]:
        """Слоты, проверенные трюком «Проверка» (на них оверлей рисует розовое пламя)."""
        return {int(i) for i, g in enumerate(self.glasses) if g.get("checked")}

    def drink_ids(self) -> list[str]:
        return [g["drink_id"] for g in self.glasses]

    def abvs(self) -> list[int]:
        return [int(g["abv"]) for g in self.glasses]

    def present_abvs(self) -> list[int]:
        """РАЗНЫЕ крепости на стойке ПРЯМО СЕЙЧАС, по возрастанию — то, что пишется сбоку.

        Порядок НЕ раскрывается: список отсортирован, а не идёт слева направо.
        """
        return abvs_present(self.drink_ids())

    # ------------------------------------------------------------------
    def select(self, slot: int) -> int:
        slot = int(slot)
        if 0 <= slot < 3:
            self.selected = slot
        return self.selected

    def min_real_slot(self) -> int:
        """Слот с минимальным настоящим ABV (то, что игрок надеется угадать)."""
        best = min(self.glasses, key=lambda g: (int(g["abv"]), int(g["slot"])))
        return int(best["slot"])

    def can_change_free(self) -> bool:
        return (not self.locked) and self.free_changes_left > 0

    def change_cost(self) -> float:
        return 0.0 if self.free_changes_left > 0 else CHANGE_EXTRA_COST_DRUNK

    def change(self) -> dict:
        """Перестановка рюмок местами. Первый Change в раунде — строго бесплатный!"""
        if self.locked:
            return {"ok": False, "reason": "Выбор уже зафиксирован", "cost": 0.0}
        cost = self.change_cost()
        order = [0, 1, 2]
        self.rng.shuffle(order)
        if order == [0, 1, 2]:
            order = [1, 2, 0]
        old = list(self.glasses)
        self.glasses = [dict(old[i]) for i in order]  # словарь бокала со всеми флагами едет вместе с ним!
        for idx, g in enumerate(self.glasses):
            g["slot"] = idx
        self.changes_used += 1
        if self.free_changes_left > 0:
            self.free_changes_left -= 1
        self.player_drunk = float(max(0.0, min(PLAYER_DRUNK_MAX, self.player_drunk + cost)))
        self.log.append(f"Change #{self.changes_used}: рюмки перемешаны, цена {cost:.0f} опьянения.")
        return {"ok": True, "cost": cost, "free": cost == 0.0}

    # ------------------------------------------------------------------
    # Трюк «Проверка»
    # ------------------------------------------------------------------
    def grant_check_cards(self, count: int = 1) -> int:
        """Докидывает карты проверки в баланс (накопление между наборами). Возвращает новый баланс."""
        self.check_cards = max(0, int(self.check_cards) + int(count))
        return self.check_cards

    def use_check_trick(self, slot: int) -> dict:
        """Трюк «Проверка»: потратить 1 карту на рюмку `slot` и раскрыть её крепость.

        Успех: рюмка помечается `checked`+`revealed` (оверлей поджигает её розовым
        пламенем и пишет ABV над ней), карта списывается, событие `check_trick`
        уходит в `events`. Уже раскрытую рюмку повторно проверять нельзя — карта
        при этом НЕ списывается.
        """
        slot = int(slot)
        if self.locked:
            return {"ok": False, "msg": "Раунд уже выпит — трюки больше не работают", "remaining": self.check_cards}
        if not (0 <= slot < 3):
            return {"ok": False, "msg": "Такой рюмки на стойке нет", "remaining": self.check_cards}
        if self.check_cards <= 0:
            return {"ok": False, "msg": "Нет карт проверки! Новые выдаются на каждый набор рюмок.", "remaining": 0}
        glass = self.glasses[slot]
        if glass.get("revealed"):
            return {"ok": False, "msg": "Эта рюмка уже проверена — крепость видна над ней.", "remaining": self.check_cards}
        self.check_cards -= 1
        glass["revealed"] = True
        glass["checked"] = True
        abv_now = int(glass["abv"])
        msg = f"Проверка: рюмка вспыхнула розовым пламенем — её крепость {abv_now} ABV!"
        self.events.append({"type": "check_trick", "slot": slot, "abv": abv_now,
                            "drink_id": glass["drink_id"], "remaining": self.check_cards})
        self.log.append(msg)
        return {"ok": True, "trick_id": CHECK_TRICK_ID, "slot": slot, "abv": abv_now,
                "drink_id": glass["drink_id"], "remaining": self.check_cards,
                "msg": msg, "overflow": self.famsul_drunk >= FAMSUL_DRUNK_MAX - 1e-6}

    def use_trick(self, trick_id: str, slot: int | None = None) -> dict:
        """Общий вход в трюки: пока существует только «Проверка» (`check`)."""
        if trick_id == CHECK_TRICK_ID:
            return self.use_check_trick(self.selected if slot is None else slot)
        return {"ok": False, "msg": f"Неизвестный трюк: {trick_id}", "remaining": self.check_cards}

    # ------------------------------------------------------------------
    def lock_in(self, slot: int | None = None) -> dict:
        """Lock In: игрок пьёт выбранную рюмку, Фам Суль — оставшиеся (кроме уже выпитой досрочно)!"""
        if self.locked:
            return self.last_result or {}
        if slot is not None:
            self.select(slot)
        self.locked = True
        self.lock_reason = "lock_in" if slot is not None else "auto"
        chosen_idx = int(self.selected)
        self.chosen_slot = chosen_idx
        chosen = self.glasses[chosen_idx]

        drunk_before = float(self.player_drunk)
        sobriety_before = max(0.0, min(PLAYER_DRUNK_MAX, PLAYER_DRUNK_MAX - drunk_before))

        # --- ИГРОК ПЬЁТ ВЫБРАННУЮ ---
        drank_abv = int(chosen["abv"])
        if drank_abv < 0:
            before = self.player_drunk
            relief = abs(player_intoxication_gain(drank_abv)) * (2.0 if self.greed_active else 1.0)
            self.player_drunk = max(0.0, before - relief)
            restored = before - self.player_drunk
            heal = 8.0 + (14.0 if self.greed_active else 0.0)
            self.events.append({"type": "player_heal", "amount": heal})
            self.events.append({"type": "player_drank_water", "relief": restored})
            self.log.append(f"Вода: трезвость +{restored:.0f}%, лечение +{heal:.0f} HP.")
            player_effect = f"Вода: трезвость +{restored:.0f}%, лечение +{heal:.0f} HP!"
            player_drink_delta = -restored
        else:
            gain = float(player_intoxication_gain(drank_abv))
            self.player_drunk = min(PLAYER_DRUNK_MAX, self.player_drunk + gain)
            player_effect = f"Ты осушил стакан крепостью {drank_abv} ABV (+{gain:.0f} к опьянению)!"
            player_drink_delta = gain
        sobriety_after = max(0.0, min(PLAYER_DRUNK_MAX, PLAYER_DRUNK_MAX - float(self.player_drunk)))

        # --- ФАМ СУЛЬ ПЬЁТ ОСТАВШИЕСЯ НЕВЫПИТЫЕ РЮМКИ ---
        others = [g for i, g in enumerate(self.glasses) if i != chosen_idx and not g.get("pre_drunk", False)]
        if not others:
            # Страховка: хотя бы одна оставшаяся рюмка у неё должна быть!
            others = [self.glasses[i] for i in range(3) if i != chosen_idx][:1]
        famsul_details = []
        for g in others:
            abv = int(g["abv"])
            gain_f = float(famsul_drink_gain(abv))
            before_f = self.famsul_drunk
            self.famsul_drunk = max(0.0, min(FAMSUL_DRUNK_MAX, self.famsul_drunk + gain_f))
            real_delta = self.famsul_drunk - before_f
            famsul_details.append({"drink_id": g["drink_id"], "name": DRINKS[g["drink_id"]]["name"],
                                   "abv": abv, "gain": gain_f, "applied": real_delta})
            self.log.append(f"Фам Суль допивает «{DRINKS[g['drink_id']]['name']}» (ABV {abv}): шкала +{real_delta:.1f} -> {self.famsul_drunk:.1f}/40.")

        self._check_overflow(source="Шот-рулетка: оставшиеся напитки")
        overflow = self.famsul_drunk >= FAMSUL_DRUNK_MAX - 1e-6
        good_for_player = drank_abv == min(g["abv"] for g in self.glasses)
        if not overflow and good_for_player:
            penalty_dmg = 45.0 if (others and sum(o["abv"] for o in others) >= 6) else 18.0
            self.events.append({"type": "sergey_damage", "amount": penalty_dmg, "reason": "player_outplayed"})
            self.log.append(f"Трезвая рука! Сергей ловит облом и получает {penalty_dmg:.0f} урона от штрафного замеса.")

        res = {
            "slot": chosen_idx,
            "chosen_drink_id": chosen["drink_id"],
            "chosen_name": DRINKS[chosen["drink_id"]]["name"],
            "chosen_abv": drank_abv,
            "player_drink_delta": player_drink_delta,
            "player_drunk_before": drunk_before,
            "player_drunk": self.player_drunk,
            # Реальное изменение ТРЕЗВОСТИ в процентах (с учётом обрезки шкалы 0..100):
            "player_sobriety_before": sobriety_before,
            "player_sobriety_after": sobriety_after,
            "player_sobriety_delta": sobriety_after - sobriety_before,
            "famsul_details": famsul_details,
            "famsul_drunk": self.famsul_drunk,
            "overflow": overflow,
            "good_for_player": good_for_player,
            "player_effect": player_effect,
            "reason": self.lock_reason,
        }
        self.last_result = res
        self.events.append({"type": "round_result", "result": res})
        return res

    # ------------------------------------------------------------------
    def use_sin(self, sin_id: str) -> dict:
        """Применяет одну из 7 карт грехов (каждая — один раз за раунд)."""
        sin = SIN_MAP.get(sin_id)
        if sin is None:
            return {"ok": False, "msg": "Неизвестная карта греха"}
        if sin_id in self.used_sins:
            return {"ok": False, "msg": f"Грех «{sin['name']}» уже использован в этом раунде"}
        self.used_sins.add(sin_id)
        msg = ""

        if sin_id == "pride":
            self.glasses[self.selected]["revealed"] = True
            abv_now = self.glasses[self.selected]["abv"]
            msg = f"Гордыня: настоящая крепость выбранной рюмки — {abv_now} ABV!"

        elif sin_id == "lust":
            self._add_famsul_drunk(9.0, source="Грех Похоти")
            msg = f"Похоть: Фам Суль краснеет и пригубливает — её шкала {self.famsul_drunk:.0f}/40!"

        elif sin_id == "greed":
            self.greed_active = True
            msg = f"Жадность: вода восстанавливает вдвое больше трезвости и лечит +14 HP дополнительно!"

        elif sin_id == "envy":
            self.envy_revealed = True
            max_abv = max(int(g["abv"]) for g in self.glasses)
            self.marked_danger = {i for i, g in enumerate(self.glasses) if int(g["abv"]) == max_abv}
            msg = f"Зависть: красной рамкой отмечена самая крепкая рюмка ({max_abv} ABV)."

        elif sin_id == "gluttony":
            # Выбираем случайный ещё не выпитый ею бокал (она не пьёт свой же уже выпитый!):
            avail = [i for i, g in enumerate(self.glasses) if not g.get("pre_drunk", False)] or [0]
            idx = self.rng.choice(avail)
            g = self.glasses[idx]
            g["pre_drunk"] = True
            self._add_famsul_drunk(float(famsul_drink_gain(int(g["abv"]))), source="Грех Чревоугодия")
            msg = f"Чревоугодие: Фам Суль САМА выпила «{DRINKS[g['drink_id']]['name']}» ({g['abv']} ABV)! На Lock In этот бокал уже пуст. Шкала: {self.famsul_drunk:.0f}/40."

        elif sin_id == "wrath":
            self.events.append({"type": "sergey_damage", "amount": 40.0, "reason": "sin_wrath"})
            msg = "Гнев бьёт в стол! Сергей получает 40 чистого урона."

        elif sin_id == "sloth":
            # Таймера у раунда больше нет — Леность теперь возвращает бесплатный Change.
            self.free_changes_left = max(1, self.free_changes_left)
            msg = "Леность растягивает момент: следующий Change в этом раунде снова БЕСПЛАТНЫЙ!"

        self.log.append(msg)
        return {"ok": True, "sin_id": sin_id, "msg": msg, "overflow": self.famsul_drunk >= FAMSUL_DRUNK_MAX - 1e-6}

    def _add_famsul_drunk(self, amount: float, source: str = "") -> None:
        before = self.famsul_drunk
        self.famsul_drunk = max(0.0, min(FAMSUL_DRUNK_MAX, self.famsul_drunk + amount))
        self.events.append({"type": "famsul_sin_drink", "delta": self.famsul_drunk - before, "source": source})
        self._check_overflow(source)

    def _check_overflow(self, source: str = "") -> None:
        if self.famsul_drunk >= FAMSUL_DRUNK_MAX - 1e-6 and not self._overflow_emitted:
            self._overflow_emitted = True
            self.events.append({
                "type": "famsul_overflow",
                "sergey_damage": 240.0,
                "stun_seconds": 5.5,
                "famsul_drunk": self.famsul_drunk,
                "source": source,
            })
            self.log.append("ШКАЛА ФАМ СУЛЬ ПЕРЕПОЛНЕНА (40/40)! Хмельный мега-перегар ОГЛУШАЕТ И БЁТ ТОЛЬКО СЕРГЕЯ!")

    def update(self, dt: float) -> bool:
        """Шагает логика раунда. Лимита времени НЕТ: сам по себе раунд никогда не лочится."""
        return bool(self.locked)

    def drain_events(self) -> list[dict]:
        ev = self.events[:]
        self.events.clear()
        return ev


# ---------------------------------------------------------------------------
def blind_choice(round_obj: RouletteRound, rng: random.Random | None = None) -> int:
    """Чистое угадывание без информации: случайная рюмка (шанс слабейшей ≈ 1/3)."""
    return int((rng or round_obj.rng).randrange(3))


def visual_color_choice(round_obj: RouletteRound) -> int:
    """Совместимость со старым именем: выбрать настоящий минимум ABV."""
    return round_obj.min_real_slot()


def simulate_blind_strategy(n: int = 20000, seed: int | None = 12345) -> float:
    """Доля раундов, где случайный выбор попадает в рюмку с НАИМЕНЬШИМ настоящим ABV (≈1/3)."""
    rng = random.Random(seed)
    wins = 0
    total = int(n)
    if total <= 0:
        return 0.0
    for _ in range(total):
        r = RouletteRound(rng=rng, player_drunk=0.0, famsul_drunk=0.0)
        chosen = blind_choice(r, rng)
        if int(r.glasses[chosen]["abv"]) == min(r.abvs()):
            wins += 1
    return wins / total


__all__ = [
    "DRINKS",
    "DRINK_IDS",
    "REFERENCE_DRINKS",
    "FAMSUL_DRUNK_MAX",
    "PLAYER_DRUNK_MAX",
    "DEFAULT_ROUND_SECONDS",
    "CHANGE_EXTRA_COST_DRUNK",
    "CHECK_TRICK_ID",
    "CHECK_DOUBLE_CHANCE",
    "TRICK_CARDS",
    "TRICK_MAP",
    "roll_check_cards_granted",
    "SIN_CARDS",
    "SIN_MAP",
    "RouletteRound",
    "blind_choice",
    "visual_color_choice",
    "simulate_blind_strategy",
    "famsul_drink_gain",
    "player_intoxication_gain",
]
