# -*- coding: utf-8 -*-
"""ТикТоки у Алексея Навального: платный просмотр уникальных роликов.

Правила:
  * каждый ролик стоит `TIKTOK_SHOP_PRICE` красных монет;
  * ролик продаётся только один раз: купленные (`profile.data["tiktok_shop_bought"]`)
    из пула исключаются и больше не выпадают;
  * интерфейс — обычный ТикТок (телефон, реакции, полоса прогресса), но пропуск
    открывается через `TIKTOK_SHOP_SKIP_AFTER` (30 с) вместо 10 с.
"""
from __future__ import annotations

from game.core.coin_rewards import red_coin_balance, spend_red_coins
from game.video_player import TIKTOK_VIDEO_IDS

TIKTOK_SHOP_PRICE = 500
TIKTOK_SHOP_SKIP_AFTER = 30.0
BOUGHT_KEY = "tiktok_shop_bought"


def bought_ids(profile) -> list[str]:
    data = getattr(profile, "data", None)
    if not isinstance(data, dict):
        return []
    raw = data.get(BOUGHT_KEY)
    return [str(x) for x in raw] if isinstance(raw, list) else []


def available_ids(profile, video_ids: tuple[str, ...] = TIKTOK_VIDEO_IDS) -> list[str]:
    """Ролики, которые ещё можно купить (не покупались ранее)."""
    taken = set(bought_ids(profile))
    return [vid for vid in video_ids if vid not in taken]


def buy_tiktok(profile, rng, video_ids: tuple[str, ...] = TIKTOK_VIDEO_IDS) -> tuple[str | None, str]:
    """Покупка случайного уникального ролика. Возвращает (vid_id | None, сообщение)."""
    pool = available_ids(profile, video_ids)
    if not pool:
        return None, "Все ТикТоки у Навального уже куплены"
    if red_coin_balance(profile) < TIKTOK_SHOP_PRICE:
        return None, f"Не хватает монет: нужно {TIKTOK_SHOP_PRICE}"
    if not spend_red_coins(profile, TIKTOK_SHOP_PRICE, save=False):
        return None, f"Не хватает монет: нужно {TIKTOK_SHOP_PRICE}"
    vid = rng.choice(pool)
    data = profile.data
    data.setdefault(BOUGHT_KEY, []).append(vid)
    try:
        profile.save()
    except Exception:
        pass
    return vid, "ТикТок куплен"
