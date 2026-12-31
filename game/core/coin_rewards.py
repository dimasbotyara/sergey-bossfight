# -*- coding: utf-8 -*-
"""Красные монеты: единый кошелёк, награды за бой и защита от абуза.

Монеты одни на всю игру и хранятся в профиле (`profile.data["coins"]`):
их собирает сюжетный День 3 (наземные монеты на карте), их же платит
свободный бой после смерти/победы, и ими же расплачивается магазин
Навального. Раньше баланс Дня 3 жил только в памяти сцены и сгорал при
перезапуске — теперь каждая покупка/подбор сразу пишется в профиль.

Выплата за бой считается чистой функцией `compute_coin_reward`
(её легко тестировать без pygame и боя):

* снос меньше `COIN_MIN_PCT` (10%) HP Сергея — 0 («пустая» попытка);
* прогресс платится по `COIN_PROGRESS_PER_PCT` за каждый процент,
  множитель сложности на ПОРАЖЕНИИ приглушён (растёт только вместе
  с процентом сноса), поэтому фармить «Кошмар» короткой смертью на 10%
  не выгоднее, чем честный бой на низкой сложности;
* уже оплаченный на этой паре режим+сложность прогресс при повторе
  платится лишь по ставке `COIN_REPEAT_FRACTION` (20%) — цикл
  «сносил 10% → специально умер → получил снова» перестаёт работать;
* победа даёт отдельную премию по сложности каждую победу (честный
  выигрыш фармить можно и нужно — это нормальная петля игры);
* читы (`cheats_used` или активные cheat_* флаги боя) — 0 монет;
* сдача (южный проём) — повторная часть не платится вовсе;
* серия коротких смертей/сдач на одном и том же прогрессе
  (`COIN_FARM_STREAK_LIMIT` подряд, бой <45 с и снос <20% без роста
  больше чем на 2 п.п.) помечается как попытка абуза: выплата 0.

Минимум `COIN_MIN_REWARD` (250) гарантируется за первый выход на 10%+:
для повторной попытки на уже оплаченные 10% действует ставка 20% —
иначе анти-фарм не имел бы смысла.
"""
from __future__ import annotations

import math

from game.core.config import (
    COIN_DIFFICULTY_MULTIPLIERS,
    COIN_FARM_MAX_PCT,
    COIN_FARM_MAX_TIME,
    COIN_FARM_PROGRESS_SLACK,
    COIN_FARM_STREAK_LIMIT,
    COIN_MIN_PCT,
    COIN_MIN_REWARD,
    COIN_PROGRESS_PER_PCT,
    COIN_REPEAT_FRACTION,
    COIN_WIN_BONUSES,
    DIFFICULTY_PRESETS,
)
from game.core.navalniy_barks import record_battle_outcome

_COIN_KEYS = ("balance", "paid_best", "farm_streak", "abuse_attempts",
              "empty_attempts", "total_earned", "day3_collected", "last_reward")


def _round_half_up(value: float) -> int:
    return int(math.floor(float(value) + 0.5))


def _safe_int(value, default: int = 0) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return int(default)
    if not math.isfinite(number):
        return int(default)
    return int(number)


def _safe_float(value, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    return number if math.isfinite(number) else float(default)


def normalize_difficulty(difficulty: str) -> str:
    """Неизвестная сложность считается «Честным 67», как и везде в игре."""
    key = str(difficulty or "normal")
    return key if key in DIFFICULTY_PRESETS else "normal"


def paid_best_key(mode: str, difficulty: str) -> str:
    return f"{mode}|{normalize_difficulty(difficulty)}"


def sanitize_coin_state(raw) -> dict:
    """Приводит сохранённое состояние монет к целому виду при любом мусоре в JSON."""
    fresh = {
        "balance": 0,
        "paid_best": {},
        "farm_streak": 0,
        "abuse_attempts": 0,
        "empty_attempts": 0,
        "total_earned": 0,
        "day3_collected": [],
        "last_reward": None,
    }
    if not isinstance(raw, dict):
        return fresh
    fresh["balance"] = max(0, _safe_int(raw.get("balance", 0)))
    paid = raw.get("paid_best")
    if isinstance(paid, dict):
        clean: dict[str, float] = {}
        for k, v in paid.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                clean[str(k)] = round(max(0.0, min(100.0, _safe_float(v))), 1)
        fresh["paid_best"] = clean
    for key in ("farm_streak", "abuse_attempts", "empty_attempts", "total_earned"):
        fresh[key] = max(0, _safe_int(raw.get(key, 0)))
    collected = raw.get("day3_collected")
    if isinstance(collected, list):
        cleaned: list[int] = []
        for x in collected:
            if isinstance(x, bool):
                continue
            try:
                number = float(x)
            except (TypeError, ValueError, OverflowError):
                continue
            if math.isfinite(number) and number >= 0:
                cleaned.append(int(number))
        fresh["day3_collected"] = list(dict.fromkeys(cleaned))
    last = raw.get("last_reward")
    if isinstance(last, dict):
        fresh["last_reward"] = last
    return fresh


def coin_state(profile) -> dict:
    """Живое состояние кошелька в профиле (создаётся при первом обращении)."""
    data = getattr(profile, "data", None)
    if not isinstance(data, dict):
        # Фейковый профиль без хранилища: временное состояние только на вызов.
        return sanitize_coin_state(None)
    state = data.get("coins")
    if not isinstance(state, dict) or any(k not in state for k in _COIN_KEYS):
        state = sanitize_coin_state(state if isinstance(state, dict) else None)
        data["coins"] = state
    return state


def _save(profile, save: bool = True) -> None:
    if save and profile is not None and hasattr(profile, "save"):
        try:
            profile.save()
        except Exception:
            pass


def red_coin_balance(profile) -> int:
    return max(0, _safe_int(coin_state(profile).get("balance", 0)))


def set_red_coin_balance(profile, amount: int, *, save: bool = True) -> int:
    state = coin_state(profile)
    state["balance"] = max(0, _safe_int(amount))
    _save(profile, save)
    return state["balance"]


def credit_red_coins(profile, amount: int, *, save: bool = True, earned: bool = True) -> int:
    """Положить монеты на баланс (+в суммарно заработанные), вернуть новый баланс."""
    state = coin_state(profile)
    gained = max(0, _safe_int(amount))
    state["balance"] = max(0, _safe_int(state.get("balance", 0))) + gained
    if earned:
        state["total_earned"] = max(0, _safe_int(state.get("total_earned", 0))) + gained
    _save(profile, save)
    return state["balance"]


def spend_red_coins(profile, amount: int, *, save: bool = True) -> bool:
    """Списать монеты, если хватает; баланс никогда не уходит в минус."""
    state = coin_state(profile)
    price = max(0, _safe_int(amount))
    balance = max(0, _safe_int(state.get("balance", 0)))
    if balance < price:
        return False
    state["balance"] = balance - price
    _save(profile, save)
    return True


def collected_day3_coins(profile) -> set[int]:
    return {int(x) for x in coin_state(profile).get("day3_collected", [])}


def mark_day3_coin_collected(profile, index: int, *, save: bool = True) -> bool:
    """Отметить наземную монету Дня 3 собранной навсегда. True — впервые."""
    state = coin_state(profile)
    idx = max(0, _safe_int(index))
    collected = state.setdefault("day3_collected", [])
    if idx in collected:
        return False
    collected.append(idx)
    _save(profile, save)
    return True


# ---------------------------------------------------------------------------
# Формула награды за бой
# ---------------------------------------------------------------------------

def compute_coin_reward(
    *,
    mode: str,
    difficulty: str,
    win: bool,
    pct_dealt: float,
    battle_time: float = 0.0,
    cheats_used: bool = False,
    surrendered: bool = False,
    story_mode: bool = False,
    paid_best_pct: float = 0.0,
    farm_streak: int = 0,
) -> dict:
    """Чистая формула выплаты за один завершённый бой.

    Возвращает словарь с `total`, построчными `lines` (сумма строк всегда
    равна `total`), `new_paid_best_pct` и новой `farm_streak` — всё, что
    нужно сохранить в профиль и показать игроку на экране смерти/победы
    и в оверлее главного меню.
    """
    diff_key = normalize_difficulty(difficulty)
    pct = max(0.0, min(100.0, _safe_float(pct_dealt)))
    if win:
        pct = 100.0
    paid_best = max(0.0, min(100.0, _safe_float(paid_best_pct)))
    streak_before = max(0, _safe_int(farm_streak))
    elapsed = max(0.0, _safe_float(battle_time))

    base = {
        "total": 0,
        "lines": [],
        "pct_dealt": round(pct, 1),
        "difficulty": diff_key,
        "win": bool(win),
        "surrendered": bool(surrendered),
        "cheats_used": bool(cheats_used),
        "story_mode": bool(story_mode),
        "abuse_detected": False,
        "empty_attempt": False,
        "reason": "",
        "new_paid_best_pct": round(paid_best, 1),
        "farm_streak": streak_before,
    }

    if story_mode:
        base["reason"] = "story"
        base["lines"] = [{"label": "Сюжетный бой — красные монеты не начисляются", "amount": 0}]
        return base

    if cheats_used:
        base["reason"] = "cheats"
        # Одна короткая строка вместо двух длинных: в плашке награды она не
        # сжимается в нечитаемый мелкий шрифт и не дублирует мысль про читы.
        base["lines"] = [{"label": "x0 Читерский бой", "amount": 0}]
        return base

    empty = pct < COIN_MIN_PCT - 1e-6
    # Серия «коротких одинаковых смертей»: короткий бой, малый снос и нет
    # заметного роста к уже оплаченному прогрессу. Пустая попытка (меньше
    # 10%) на короткой дистанции тоже идёт в серию — это её частный случай.
    short = elapsed < COIN_FARM_MAX_TIME
    no_growth = pct <= paid_best + COIN_FARM_PROGRESS_SLACK + 1e-9
    low_effort = (not win) and short and (
        empty or (pct < COIN_FARM_MAX_PCT and no_growth)
    )
    new_streak = streak_before + 1 if low_effort else 0
    base["farm_streak"] = new_streak
    base["empty_attempt"] = bool(empty and not win)

    if empty:
        base["reason"] = "below_threshold"
        base["abuse_detected"] = new_streak >= COIN_FARM_STREAK_LIMIT
        base["lines"] = [
            {"label": f"Снесено {pct:.1f}% HP Сергея — меньше минимума {COIN_MIN_PCT:.0f}%", "amount": 0},
            {"label": f"Минимум для выплаты — {COIN_MIN_REWARD} монет за первые {COIN_MIN_PCT:.0f}%", "amount": 0},
        ]
        if base["abuse_detected"]:
            base["lines"].append(
                {"label": "Анти-фарм: пустые короткие попытки подряд засчитаны как абуз", "amount": 0})
        return base

    diff_mult = float(COIN_DIFFICULTY_MULTIPLIERS.get(diff_key, 1.25))
    if win:
        effective_mult = diff_mult
    else:
        # На поражении множитель сложности растёт только с процентом сноса:
        # смерть на 10% «Кошмара» почти не выгоднее смерти на 10% лёгкой.
        effective_mult = 1.0 + (diff_mult - 1.0) * (pct / 100.0)
    base["effective_multiplier"] = round(effective_mult, 4)

    gross_total = _round_half_up(COIN_PROGRESS_PER_PCT * pct * effective_mult)
    new_pct = max(0.0, pct - paid_best)
    repeat_pct = min(paid_best, pct)
    gross_new = _round_half_up(COIN_PROGRESS_PER_PCT * new_pct * effective_mult)
    gross_repeat = max(0, gross_total - gross_new)
    repeat_paid = 0 if surrendered else _round_half_up(gross_repeat * COIN_REPEAT_FRACTION)

    lines: list[dict] = []
    if new_pct > 0.0:
        lines.append({
            "label": f"Новый прогресс: {new_pct:.1f}% HP Сергея (всего {pct:.1f}%)",
            "amount": gross_new,
        })
    if gross_repeat > 0:
        if surrendered:
            lines.append({
                "label": f"Повтор прогресса {repeat_pct:.1f}% за сдачу не платится",
                "amount": 0,
            })
        else:
            lines.append({
                "label": f"Повтор прогресса {repeat_pct:.1f}% ×{COIN_REPEAT_FRACTION:.0%}",
                "amount": repeat_paid,
            })

    progress_paid = gross_new + repeat_paid

    # Минимум 250 — гарантия за первый выход на 10%+ (новый прогресс).
    # Повтор той же десятки платится по ставке 20%, иначе смертью
    # можно было бы бесконечно фармить минимум.
    min_top_up = 0
    if paid_best < COIN_MIN_PCT <= pct + 1e-9 and progress_paid < COIN_MIN_REWARD:
        min_top_up = COIN_MIN_REWARD - progress_paid
        lines.append({
            "label": f"Минимум за первые {COIN_MIN_PCT:.0f}% HP Сергея",
            "amount": min_top_up,
        })
        progress_paid = COIN_MIN_REWARD

    win_bonus = 0
    if win:
        win_bonus = int(COIN_WIN_BONUSES.get(diff_key, 1300))
        lines.append({"label": "Победа над Сергеем", "amount": win_bonus})

    would_be = progress_paid + win_bonus

    if (not win) and new_streak >= COIN_FARM_STREAK_LIMIT:
        base["reason"] = "farm_abuse"
        base["abuse_detected"] = True
        base["would_be_total"] = would_be
        base["lines"] = [
            {"label": (f"Анти-фарм: {new_streak} коротких смерти/сдачи подряд "
                       f"на прогрессе {pct:.1f}% без роста"), "amount": 0},
            {"label": f"Выплата удержана (было бы {would_be})", "amount": 0},
        ]
        return base

    base["reason"] = "win" if win else "progress"
    if surrendered and not win:
        base["reason"] = "surrender"
    base["lines"] = lines
    base["total"] = would_be
    base["new_paid_best_pct"] = round(max(paid_best, pct), 1)
    return base


def award_battle_coin_reward(
    profile,
    *,
    mode: str,
    difficulty: str,
    win: bool,
    pct_dealt: float,
    battle_time: float = 0.0,
    cheats_used: bool = False,
    surrendered: bool = False,
    story_mode: bool = False,
) -> dict:
    """Посчитать выплату за бой и сразу применить её к профилю (с сохранением).

    Обновляет баланс, оплаченный прогресс пары режим+сложность, серию
    анти-фарма и счётчики пустых/абузных попыток, а также запоминает
    последнюю награду (`last_reward`) для экрана смерти/победы и оверлея
    главного меню. Возвращает награду с добавленным `balance_after`.
    """
    state = coin_state(profile)
    key = paid_best_key(mode, difficulty)
    paid_before = _safe_float((state.get("paid_best") or {}).get(key, 0.0))
    reward = compute_coin_reward(
        mode=mode,
        difficulty=difficulty,
        win=win,
        pct_dealt=pct_dealt,
        battle_time=battle_time,
        cheats_used=cheats_used,
        surrendered=surrendered,
        story_mode=story_mode,
        paid_best_pct=paid_before,
        farm_streak=_safe_int(state.get("farm_streak", 0)),
    )

    # Применяем только то, что реально должно попасть в сейв: читы,
    # сюжет и удержанная абуз-выплата оплаченный прогресс не сжигают —
    # честная попытка на тот же прогресс потом всё равно заплатит.
    if not reward["cheats_used"] and not reward.get("abuse_detected"):
        paid_map = state.setdefault("paid_best", {})
        if isinstance(paid_map, dict):
            paid_map[key] = float(reward["new_paid_best_pct"])
    if not reward["cheats_used"] and not story_mode:
        state["farm_streak"] = int(reward["farm_streak"])
    if reward.get("empty_attempt"):
        state["empty_attempts"] = _safe_int(state.get("empty_attempts", 0)) + 1
    if reward.get("abuse_detected"):
        state["abuse_attempts"] = _safe_int(state.get("abuse_attempts", 0)) + 1

    total = max(0, _safe_int(reward.get("total", 0)))
    if total:
        state["balance"] = max(0, _safe_int(state.get("balance", 0))) + total
        state["total_earned"] = _safe_int(state.get("total_earned", 0)) + total
    reward["balance_after"] = max(0, _safe_int(state.get("balance", 0)))
    reward["mode"] = str(mode)

    # Lifetime-статистика рядом с остальной боевой статистикой.
    data = getattr(profile, "data", None)
    if isinstance(data, dict) and isinstance(data.get("stats"), dict):
        stats = data["stats"]
        if total:
            stats["coins_earned"] = _safe_int(stats.get("coins_earned", 0)) + total
        if reward.get("empty_attempt"):
            stats["coin_empty_attempts"] = _safe_int(stats.get("coin_empty_attempts", 0)) + 1
        if reward.get("abuse_detected"):
            stats["coin_abuse_attempts"] = _safe_int(stats.get("coin_abuse_attempts", 0)) + 1

    state["last_reward"] = dict(reward)
    _save(profile, True)
    # Реплики Навального: стрики побед/поражений, читы, позор на первой
    # сложности и т.д. — всё это всплывёт облачком при подходе к лавке.
    record_battle_outcome(
        profile,
        win=bool(win),
        cheats_used=bool(reward["cheats_used"]),
        difficulty=difficulty,
        surrendered=bool(surrendered),
        pct_dealt=pct_dealt,
        battle_time=battle_time,
        abuse_detected=bool(reward.get("abuse_detected")),
        empty_attempt=bool(reward.get("empty_attempt")),
        story_mode=bool(story_mode),
    )
    return reward
