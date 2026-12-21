# -*- coding: utf-8 -*-
"""Шот-рулетка по мотивам Drunken Goddess Reflux — ЧИСТАЯ ЛОГИКА без pygame!

Правила по ТЗ:
- В баре 4 вида напитков с разными степенями крепости (`abv` из `game/data/drink_data.py`):
    * Вода (`water`)         — ABV = -3 (снижает опьянение игрока, Фам Суль её шкалу тоже охлаждает!)
    * Хеллмаут (`hellmouth`) — ABV = 1
    * Хеллкила (`hellquila`) — ABV = 5
    * Хеллспиритус (`hellspirytus`) — ABV = 9
- В каждом раунде на стойке стоят ТРИ РАЗНЫХ напитка.
- В 50% раундов этикетки запахов висят на своих настоящих напитках; в другие 50% раундов
  **перемешаны ТОЛЬКО этикетки запахов** (равномерная случайная перестановка 3 этикеток между бокалами),
  а **цвет жидкости (`liquid`/`glow`) и форма стакана всегда честные** — от настоящего напитка!
  Благодаря этому стратегия «выпить рюмку, на этикетке которой запах с наименьшим ABV» выигрывает
  ровно в `0.5 * 1 + 0.5 * (1/3) = 2/3 ≈ 0.6667` случаев (лежит в [0.60, 0.75]), а стратегия
  «смотреть на честный цвет жидкости» выигрывает всегда (1.0).
- Кнопка **Change** в раунде: первый раз перемешивает положение рюмок на стойке **БЕСПЛАТНО**
  (пометки и предварительно выпитые стаканы едут вместе со своими стаканами!), следующие Change стоят
  +4 единицы опьянения игроку за лишнюю суету. **Lock In** подтверждает выбор выбранной рюмки.
- Игрок выпивает ВЫБРАННУЮ им рюмку (вода снижает его опьянение на 9 при базе, с картой Жадности — на 18!).
  **Фам Суль выпивает ОСТАВШИЕСЯ НЕВЫПИТЫЕ ДВЕ рюмки** в свою шкалу опьянения (диапазон **0..40**).
  Переполнение её шкалы (>= 40) **оглушает и бьёт ТОЛЬКО Сергея** (игрок от этого не страдает!).
- Семь карт грехов (`SIN_CARDS`) имеют реальные игровые эффекты на шкалы, HP Сергея, таймер и знание игрока.

Файл полностью независим от pygame и подходит для прямого юнит-тестирования.
"""
from __future__ import annotations

import random

from game.data.drink_data import (
    DRINKS,
    DRINK_IDS,
    famsul_drink_gain,
    player_intoxication_gain,
)

FAMSUL_DRUNK_MAX = 40.0
PLAYER_DRUNK_MAX = 100.0
DEFAULT_ROUND_SECONDS = 28.0
CHANGE_EXTRA_COST_DRUNK = 4.0
REFERENCE_DRINKS: tuple[str, ...] = tuple(DRINK_IDS)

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
        "desc": "Вода в этом раунде снимает с игрока ×2 опьянения и даёт дополнительные +14 HP.",
        "short": "Вода действует ×2 и лечит +14 HP",
    },
    {
        "id": "envy",
        "num": 4,
        "name": "Зависть",
        "orig": "Envy",
        "color": (104, 224, 124),
        "emote": "judging",
        "desc": "Узнаёшь, перемешаны ли этикетки, и видишь красную рамку на самом крепком напитке.",
        "short": "Правда об этикетках + метка сильнейшего",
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
        "desc": "Наносит Сергею 40 чистого урона (событие `sergey_damage` для боя) и снижает опьянение игрока на 6.",
        "short": "Сергею −40 HP, игроку −6 опьянения",
    },
    {
        "id": "sloth",
        "num": 7,
        "name": "Леность",
        "orig": "Sloth",
        "color": (154, 146, 246),
        "emote": "sleepy",
        "desc": "Таймер раунда снова полные 28 секунд, а следующий Change в этом раунде снова бесплатный.",
        "short": "Полный таймер + следующий Change бесплатно",
    },
]

SIN_MAP: dict[str, dict] = {c["id"]: c for c in SIN_CARDS}


class RouletteRound:
    """Один раунд шот-рулетки. Чистая логика, никаких графических зависимостей.

    `glasses` — список из 3 словарей (слева направо, позиции `slot` = 0, 1, 2). У каждого:
      * `drink_id` — настоящий id напитка В БОКАЛЕ;
      * `abv` — настоящий `abv` (`-3`, `1`, `5` или `9`);
      * `liquid`, `glow`, `rim`, `glass`, `ice`, `steam` — ЧЕСТНЫЕ цвет и форма бокала (никогда не подделываются!);
      * `smell_label` — id напитка, чей запах указан на этикетке (в 50% раундов не совпадает с `drink_id`);
      * `smell_text` — читаемое описание запаха с этикетки;
      * `revealed` — раскрыт ли игроку истинный ABV (через карту «Гордыня»);
      * `pre_drunk` — True, если Фам Суль уже выпила этот бокал досрочно («Чревоугодие»).
    """

    def __init__(
        self,
        rng: random.Random | None = None,
        player_drunk: float = 0.0,
        famsul_drunk: float = 0.0,
        duration: float = DEFAULT_ROUND_SECONDS,
        forced_shuffled: bool | None = None,
        fixed_ids: tuple[str, str, str] | list[str] | None = None,
        strong_bias: bool = False,
    ) -> None:
        self.rng = rng if rng is not None else random.Random()
        self.strong_bias = strong_bias
        self.player_drunk = float(max(0.0, min(PLAYER_DRUNK_MAX, player_drunk)))
        self.famsul_drunk = float(max(0.0, min(FAMSUL_DRUNK_MAX, famsul_drunk)))
        self.duration = float(duration)
        self.time_left = float(duration)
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

        self.labels_shuffled = False
        self.glasses: list[dict] = []
        self.deal(forced_shuffled=forced_shuffled, fixed_ids=fixed_ids)

    # ------------------------------------------------------------------
    def deal(self, forced_shuffled: bool | None = None, fixed_ids=None) -> None:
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

        is_shuf = (self.rng.random() < 0.5) if forced_shuffled is None else bool(forced_shuffled)
        if is_shuf:
            labels = list(ids)
            self.rng.shuffle(labels)
        else:
            labels = list(ids)

        self.labels_shuffled = is_shuf
        self.glasses = []
        for slot, (real_id, lab_id) in enumerate(zip(ids, labels)):
            d = DRINKS[real_id]
            lab_d = DRINKS[lab_id]
            self.glasses.append({
                "slot": slot,
                "drink_id": real_id,                # Настоящее содержимое бокала
                "abv": int(d["abv"]),               # Настоящий ABV: -3, 1, 5 или 9
                "liquid": d["liquid"],              # ЧЕСТНЫЙ цвет жидкости!
                "rim": d["rim"],
                "glow": d["glow"],
                "glass": d["glass"],
                "ice": bool(d.get("ice", False)),
                "steam": float(d.get("steam", 0.0)),
                "smell_label": lab_id,              # Что написано на этикетке запаха
                "smell_abv": int(lab_d["abv"]),     # Какой ABV намекает запах
                "smell_text": lab_d["smell_honest"],
                "label_is_honest": real_id == lab_id,
                "revealed": False,
                "pre_drunk": False,
            })
        self.marked_danger.clear()
        self.log.append(f"Раздача: этикетки {'перепутаны (только запахи, цвет честный!)' if is_shuf else 'честные'}.")

    @property
    def revealed_abv(self) -> set[int]:
        """Множество ТЕКУЩИХ слотов, чей истинный ABV раскрыт игроку."""
        return {int(i) for i, g in enumerate(self.glasses) if g.get("revealed")}

    def drink_ids(self) -> list[str]:
        return [g["drink_id"] for g in self.glasses]

    def abvs(self) -> list[int]:
        return [int(g["abv"]) for g in self.glasses]

    # ------------------------------------------------------------------
    def select(self, slot: int) -> int:
        slot = int(slot)
        if 0 <= slot < 3:
            self.selected = slot
        return self.selected

    def min_label_slot(self) -> int:
        """Стратегия «верить запаху»: слот, чья этикетка запаха обещает минимальный ABV."""
        best = min(self.glasses, key=lambda g: (int(g["smell_abv"]), int(g["slot"])))
        return int(best["slot"])

    def min_real_slot(self) -> int:
        """Стратегия «смотреть на честный цвет»: слот с минимальным настоящим ABV."""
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
        self.glasses = [dict(old[i]) for i in order]  # словарь самого бокала со всеми его флагами едет вместе с ним!
        for idx, g in enumerate(self.glasses):
            g["slot"] = idx
        self.changes_used += 1
        if self.free_changes_left > 0:
            self.free_changes_left -= 1
        self.player_drunk = float(max(0.0, min(PLAYER_DRUNK_MAX, self.player_drunk + cost)))
        self.log.append(f"Change #{self.changes_used}: рюмки перемешаны, цена {cost:.0f} опьянения.")
        return {"ok": True, "cost": cost, "free": cost == 0.0}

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

        # --- ИГРОК ПЬЁТ ВЫБРАННУЮ ---
        drank_abv = int(chosen["abv"])
        if drank_abv < 0:
            water_base = abs(player_intoxication_gain(drank_abv))  # 9.0
            mult = 2.0 if self.greed_active else 1.0
            relief = water_base * mult
            before = self.player_drunk
            self.player_drunk = max(0.0, self.player_drunk - relief)
            heal = 8.0 + (14.0 if self.greed_active else 0.0)
            self.events.append({"type": "player_heal", "amount": heal})
            self.events.append({"type": "player_drank_water", "relief": before - self.player_drunk})
            self.log.append(f"Игрок выпил Воду ({drank_abv} ABV): опьянение −{before - self.player_drunk:.0f}, лечение +{heal:.0f} HP.")
            player_effect = "Ледяная вода смывает головокружение и возвращает бодрость!"
            player_drink_delta = -relief
        else:
            gain = float(player_intoxication_gain(drank_abv))
            self.player_drunk = min(PLAYER_DRUNK_MAX, self.player_drunk + gain)
            player_effect = f"Ты осушил стакан крепостью {drank_abv} ABV (+{gain:.0f} к опьянению)!"
            player_drink_delta = gain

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
            famsul_details.append({"drink_id": g["drink_id"], "abv": abv, "gain": gain_f, "applied": real_delta})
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
            "chosen_abv": drank_abv,
            "player_drink_delta": player_drink_delta,
            "player_drunk": self.player_drunk,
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
            msg = "Жадность: вода теперь снимает вдвое больше опьянения и лечит +14 HP дополнительно!"

        elif sin_id == "envy":
            self.envy_revealed = True
            max_abv = max(int(g["abv"]) for g in self.glasses)
            self.marked_danger = {i for i, g in enumerate(self.glasses) if int(g["abv"]) == max_abv}
            truth = "этикетки ЗАПУТАНЫ!" if self.labels_shuffled else "этикетки ЧЕСТНЫЕ!"
            msg = f"Зависть открыла глаза: {truth} Красной рамкой отмечена самая крепкая ({max_abv} ABV)."

        elif sin_id == "gluttony":
            # Выбираем случайный ещё не выпитый ею бокал (она не пьёт свой же уже выпитый!):
            avail = [i for i, g in enumerate(self.glasses) if not g.get("pre_drunk", False)] or [0]
            idx = self.rng.choice(avail)
            g = self.glasses[idx]
            g["pre_drunk"] = True
            self._add_famsul_drunk(float(famsul_drink_gain(int(g["abv"]))), source="Грех Чревоугодия")
            msg = f"Чревоугодие: Фам Суль САМА выпила «{DRINKS[g['drink_id']]['name']}» ({g['abv']} ABV)! На Lock In этот бокал уже пуст. Шкала: {self.famsul_drunk:.0f}/40."

        elif sin_id == "wrath":
            self.player_drunk = max(0.0, self.player_drunk - 6.0)
            self.events.append({"type": "sergey_damage", "amount": 40.0, "reason": "sin_wrath"})
            msg = "Гнев бьёт в стол! Сергей получает 40 чистого урона, твоё опьянение падает на 6."

        elif sin_id == "sloth":
            self.time_left = self.duration
            self.free_changes_left = max(1, self.free_changes_left)
            msg = "Леность растягивает секунды: таймер снова полные 28 с, следующий Change БЕСПЛАТНЫЙ!"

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
        if self.locked:
            return True
        self.time_left = max(0.0, self.time_left - float(dt))
        if self.time_left <= 0.0:
            self.lock_in(self.selected)
            return True
        return False

    def drain_events(self) -> list[dict]:
        ev = self.events[:]
        self.events.clear()
        return ev


# ---------------------------------------------------------------------------
def smell_only_choice(round_obj: RouletteRound) -> int:
    """Стратегия «верить запаху»: выбрать рюмку, этикетка которой обещает наименьший ABV."""
    return round_obj.min_label_slot()


def visual_color_choice(round_obj: RouletteRound) -> int:
    """Стратегия «смотреть на честный цвет»: выбрать настоящий минимум ABV."""
    return round_obj.min_real_slot()


def simulate_smell_strategy(n: int = 20000, seed: int | None = 12345) -> float:
    """Симулирует `n` раундов и считает долю, в которой «стратегия верить запаху» угадывает
    рюмку с НАИМЕНЬШИМ НАСТОЯЩИМ ABV (например Воду -3 ABV вместо Хеллспиритуса 9 ABV).

    Ожидание — ровно `2/3 ≈ 0.66667` (внутри [0.60, 0.75]):
      - 50% раундов — честные этикетки (угадывание 100%);
      - 50% раундов — этикетки запахов равномерно переставлены между 3 разными напитками
        (этикетка наименьшего ABV попадает на настоящий наименьший напиток в 1/3 случаев).
    """
    rng = random.Random(seed)
    wins = 0
    total = int(n)
    if total <= 0:
        return 0.0
    for _ in range(total):
        r = RouletteRound(rng=rng, player_drunk=0.0, famsul_drunk=0.0)
        chosen = smell_only_choice(r)
        if int(r.glasses[chosen]["abv"]) == min(r.abvs()):
            wins += 1
    return wins / total


__all__ = [
    "DRINKS",
    "DRINK_IDS",
    "REFERENCE_DRINKS",
    "FAMSUL_DRUNK_MAX",
    "PLAYER_DRUNK_MAX",
    "CHANGE_EXTRA_COST_DRUNK",
    "SIN_CARDS",
    "SIN_MAP",
    "RouletteRound",
    "smell_only_choice",
    "visual_color_choice",
    "simulate_smell_strategy",
    "famsul_drink_gain",
    "player_intoxication_gain",
]
