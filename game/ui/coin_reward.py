# -*- coding: utf-8 -*-
"""Отрисовка награды красными монетами за бой.

Один и тот же вид награды нужен в трёх местах: на экране смерти
(`game/ui/death_screen.py`), на оверлее победы (`BattleScene`) и в
главном меню после возвращения из боя. Разбивка приходит из
`game/core/coin_rewards.py` словарём: `total`, `lines` (label/amount),
`balance_after`.

Монеты везде красятся только обязательным `COIN_RED` (#e6482e),
как и монетки Дня 3 — не золотым.
"""
from __future__ import annotations

import pygame

from game.core.config import COIN_RED
from game.core.utils import draw_round_panel, draw_text
from game.ui.widgets import fit_font

_COIN_DARK = (34, 16, 14)
_TEXT_DIM = (214, 196, 198)


def _fmt(value: int) -> str:
    return f"{int(value):,}".replace(",", " ")


def reward_lines(reward: dict | None) -> list[tuple[str, int]]:
    """Строки разбивки (подпись, сумма) из словаря награды; пустой список без награды."""
    if not isinstance(reward, dict):
        return []
    out: list[tuple[str, int]] = []
    for line in reward.get("lines") or []:
        if isinstance(line, dict):
            try:
                out.append((str(line.get("label", "")), int(line.get("amount", 0))))
            except (TypeError, ValueError):
                continue
    return out


def reward_title(reward: dict | None) -> str:
    if not isinstance(reward, dict):
        return "Красные монеты: 0"
    total = int(reward.get("total", 0) or 0)
    return f"Красные монеты: +{_fmt(total)}" if total > 0 else "Красные монеты: 0"


def draw_coin_icon(surf: pygame.Surface, center: tuple[int, int], radius: int = 11) -> None:
    """Простая красная монетка-кружок с бликом (иконка тайла в бою недоступна)."""
    x, y = int(center[0]), int(center[1])
    pygame.draw.circle(surf, (120, 26, 18), (x, y + 2), radius)
    pygame.draw.circle(surf, COIN_RED, (x, y), radius)
    pygame.draw.circle(surf, (255, 150, 128), (x - radius // 3, y - radius // 3), max(2, radius // 4))
    pygame.draw.circle(surf, (150, 34, 24), (x, y), radius, 2)


def draw_coin_reward_panel(
    surf: pygame.Surface,
    rect: pygame.Rect,
    reward: dict | None,
    fm,
    *,
    max_lines: int = 2,
) -> None:
    """Компактная плашка награды: заголовок с итогом + первые строки разбивки.

    Полная разбивка — в оверлее главного меню; здесь помещаются одна-две
    самые важные строки причины выплаты.
    """
    if rect.w < 120 or rect.h < 36:
        return
    lines = reward_lines(reward)
    draw_round_panel(surf, rect, fill=_COIN_DARK, border=COIN_RED, radius=12, width=2, shadow=False)
    draw_coin_icon(surf, (rect.x + 22, rect.y + rect.h // 2), radius=max(7, min(12, rect.h // 3)))

    balance_after = reward.get("balance_after") if isinstance(reward, dict) else None
    balance_txt = f"Баланс: {_fmt(int(balance_after))}" if balance_after is not None else ""
    title = reward_title(reward)
    title_f = fit_font(fm, title, 16, max(120, rect.w - 210), bold=True)
    draw_text(surf, title_f, title, (rect.x + 44, rect.y + 7), COIN_RED)
    if balance_txt:
        bf = fit_font(fm, balance_txt, 13, 170, bold=True)
        draw_text(surf, bf, balance_txt, (rect.right - 14, rect.y + 9), (255, 196, 178), anchor="topright")

    if rect.h >= 52 and lines:
        shown = lines[:max_lines]
        detail = "  ·  ".join(f"{label}: +{_fmt(amount)}" if amount else label
                                for label, amount in shown)
        df = fit_font(fm, detail, 12, rect.w - 58)
        draw_text(surf, df, detail, (rect.x + 44, rect.y + 30), _TEXT_DIM)
    elif lines:
        label, amount = lines[0]
        detail = f"{label}: +{_fmt(amount)}" if amount else label
        df = fit_font(fm, detail, 12, rect.w - 58)
        draw_text(surf, df, detail, (rect.x + 44, rect.y + 27), _TEXT_DIM)


def draw_coin_reward_breakdown(
    surf: pygame.Surface,
    rect: pygame.Rect,
    reward: dict | None,
    fm,
) -> None:
    """Полная разбивка награды строками «за что — сколько» (оверлей главного меню)."""
    lines = reward_lines(reward)
    if not lines:
        draw_text(surf, fit_font(fm, "Монеты в этом бою не начислены.", 16, rect.w - 40),
                  "Монеты в этом бою не начислены.", (rect.x + 20, rect.y + 16), _TEXT_DIM)
        return
    row_h = 26
    y = rect.y + 18
    for label, amount in lines:
        amt = f"+{_fmt(amount)}" if amount else "0"
        lf = fit_font(fm, label, 15, max(120, rect.w - 190))
        draw_text(surf, lf, label, (rect.x + 22, y), (240, 232, 236))
        af = fm.current(15, bold=True)
        draw_text(surf, af, amt, (rect.right - 22, y), COIN_RED if amount else _TEXT_DIM, anchor="topright")
        y += row_h
