# -*- coding: utf-8 -*-
"""Отрисовка награды красными монетами за бой.

Один и тот же вид награды нужен в трёх местах: на экране смерти
(`game/ui/death_screen.py`), на оверлее победы (`BattleScene`) и в
главном меню после возвращения из боя. Разбивка приходит из
`game/core/coin_rewards.py` словарём: `total`, `lines` (label/amount),
`balance_after`.

Монеты везде красятся только обязательным `COIN_RED` (#e6482e),
как и монетки Дня 3 — не золотым. Иконка монеты — настоящая иконка
тайла №237 «coins» из kenney 1-bit pack (см. `tile_definitions.json`),
перекрашенная в `COIN_RED` через `colorize_surface` — так же, как
монетки Дня 3 (`Day3Scene._red_coin_icon`).
"""
from __future__ import annotations

import pygame

from game.core.config import COIN_RED, asset
from game.core.utils import colorize_surface, draw_round_panel, draw_text
from game.ui.widgets import fit_font

_COIN_DARK = (34, 16, 14)
_TEXT_DIM = (214, 196, 198)

# Тайл «coins» (иконка монеты) из kenney 1-bit pack: номер — в
# `assets/kenney_1-bit-pack/tile_definitions.json` (tiles["237"].name == "coins",
# тип icon). Иконки берутся из ПРОЗРАЧНОГО листа (как и в Дне 3 через
# `load_tile_icons()`), иначе вместо монеты был бы тёмный квадрат фона.
COIN_TILE = 237
_ICON_SHEET = ("kenney_1-bit-pack", "Tilesheet", "colored-transparent_packed.png")
_TILE_SIZE = 16
_SHEET_COLS = 49

_SHEET_CACHE: dict[str, pygame.Surface | None] = {}
_RED_ICON_CACHE: dict[int, pygame.Surface | None] = {}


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


def _kenney_sheet() -> pygame.Surface | None:
    """Прозрачный лист kenney 1-bit (кэш на процесс; None, если пак недоступен)."""
    key = "::".join(_ICON_SHEET)
    if key in _SHEET_CACHE:
        return _SHEET_CACHE[key]
    sheet: pygame.Surface | None = None
    try:
        sheet = pygame.image.load(str(asset(*_ICON_SHEET))).convert_alpha()
    except (pygame.error, OSError):
        sheet = None
    _SHEET_CACHE[key] = sheet
    return sheet


def red_coin_icon(size: int) -> pygame.Surface | None:
    """Красная иконка монеты: тайл №237 «coins», перекрашенный в COIN_RED.

    Золотой тайл перекрашивается полностью в обязательный красный #e6482e
    (см. комментарий у `COIN_RED` в `game/core/config.py`) с сохранением
    формы иконки — в точности как монетки Дня 3. Масштаб — пиксельный
    (`transform.scale`, без сглаживания). None — если пак недоступен.
    """
    sz = max(4, int(size))
    if sz in _RED_ICON_CACHE:
        return _RED_ICON_CACHE[sz]
    surf: pygame.Surface | None = None
    sheet = _kenney_sheet()
    if sheet is not None:
        col = COIN_TILE % _SHEET_COLS
        row = COIN_TILE // _SHEET_COLS
        rect = pygame.Rect(col * _TILE_SIZE, row * _TILE_SIZE, _TILE_SIZE, _TILE_SIZE)
        if rect.right <= sheet.get_width() and rect.bottom <= sheet.get_height():
            try:
                tile = sheet.subsurface(rect).copy()
                red = colorize_surface(tile, COIN_RED)
                surf = red if sz == _TILE_SIZE else pygame.transform.scale(red, (sz, sz))
            except (pygame.error, ValueError):
                surf = None
    _RED_ICON_CACHE[sz] = surf
    return surf


def draw_coin_icon(surf: pygame.Surface, center: tuple[int, int], radius: int = 11) -> None:
    """Иконка красной монеты — тайл №237 «coins» из kenney 1-bit pack.

    Тайл перекрашен в `COIN_RED` (#e6482e), как монетки Дня 3. Кружок кодом
    остаётся только запасным вариантом, если пак недоступен.
    """
    icon = red_coin_icon(max(8, int(radius) * 2))
    if icon is not None:
        surf.blit(icon, icon.get_rect(center=(int(center[0]), int(center[1]))))
        return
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
    title_h = title_f.get_height()

    # Вторая строка («за что дали») — только если она ЦЕЛИКОМ помещается
    # в плашку. Раньше обе строки рисовались по жёстким смещениям +7/+27/+30
    # при высоте плашки 42 px, а высота строки пиксельного шрифта — 22 px:
    # заголовок и разбивка накладывались друг на друга, а разбивка вылезала
    # за нижнюю рамку плашки. Теперь позиции считаются от реальной высоты
    # шрифта, а не поместившаяся строка просто не рисуется (заголовок
    # центрируется по вертикали) — переполнения за рамку больше нет.
    detail = ""
    detail_f = None
    detail_y = rect.y
    if lines:
        shown = lines[:max(1, int(max_lines))]
        detail = "  ·  ".join(f"{label}: +{_fmt(amount)}" if amount else label
                              for label, amount in shown)
        detail_f = fit_font(fm, detail, 12, rect.w - 58)
        detail_y = rect.y + 6 + title_h + 2
    show_detail = bool(detail) and detail_f is not None \
        and detail_y + detail_f.get_height() <= rect.bottom - 4

    title_y = rect.y + 6 if show_detail else rect.y + max(0, (rect.h - title_h) // 2)
    draw_text(surf, title_f, title, (rect.x + 44, title_y), COIN_RED)
    if balance_txt:
        bf = fit_font(fm, balance_txt, 13, 170, bold=True)
        draw_text(surf, bf, balance_txt, (rect.right - 14, title_y), (255, 196, 178), anchor="topright")
    if show_detail and detail_f is not None:
        draw_text(surf, detail_f, detail, (rect.x + 44, detail_y), _TEXT_DIM)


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
