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
_TEXT_MAIN = (246, 236, 240)
_ROW_FILL = (38, 20, 27)
_ROW_BORDER = (92, 42, 48)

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
    """Плашка награды: заголовок с итогом, баланс и 1–2 строки причины выплаты.

    Все шрифты в плашке — одного пиксельного кегля (высота строки 22 px),
    позиции считаются от реальной высоты шрифта, поэтому строки не
    накладываются друг на друга и не вылезают за рамку. Короткая строка
    причины (например, «x0 Читерский бой») рисуется полным размером, а не
    сжимается `fit_font` до нечитаемых 10–11 px.
    """
    if rect.w < 120 or rect.h < 36:
        return
    lines = reward_lines(reward)
    draw_round_panel(surf, rect, fill=_COIN_DARK, border=COIN_RED, radius=12, width=2, shadow=False)

    pad = 14
    icon_r = max(8, min(14, rect.h // 5))
    draw_coin_icon(surf, (rect.x + pad + icon_r, rect.centery), radius=icon_r)
    left_x = rect.x + pad + icon_r * 2 + 10
    right_pad = 14

    balance_after = reward.get("balance_after") if isinstance(reward, dict) else None
    balance_txt = f"Баланс: {_fmt(int(balance_after))}" if balance_after is not None else ""
    balance_f = None
    balance_w = 0
    if balance_txt:
        balance_f = fit_font(fm, balance_txt, 15, max(104, min(210, rect.w // 3)), bold=True)
        balance_w = balance_f.size(balance_txt)[0]

    title = reward_title(reward)
    title_max = max(80, rect.w - (left_x - rect.x) - (balance_w + 22 if balance_w else 0) - right_pad)
    title_f = fit_font(fm, title, 17, title_max, bold=True)
    title_h = title_f.get_height()

    detail_size = 15
    detail_line_h = fm.current(detail_size).get_height()
    # Сколько строк причины реально влезает в высоту плашки (без наложения):
    want = max(0, min(int(max_lines), len(lines)))
    shown = 0
    for k in range(want, 0, -1):
        if title_h + 2 + k * detail_line_h <= rect.h - 8:
            shown = k
            break
    total_h = title_h + (2 + shown * detail_line_h if shown else 0)
    top = rect.y + max(4, (rect.h - total_h) // 2)

    draw_text(surf, title_f, title, (left_x, top), COIN_RED)
    if balance_f is not None and balance_txt:
        draw_text(surf, balance_f, balance_txt, (rect.right - right_pad, top),
                  (255, 196, 178), anchor="topright")
    if shown:
        detail_max_w = max(80, rect.w - (left_x - rect.x) - right_pad * 2)
        y = top + title_h + 2
        for label, amount in lines[:shown]:
            text = f"{label}: +{_fmt(amount)}" if amount else label
            df = fit_font(fm, text, detail_size, detail_max_w)
            draw_text(surf, df, text, (left_x, y),
                      (255, 214, 200) if amount else _TEXT_DIM)
            y += detail_line_h


def draw_coin_reward_breakdown(
    surf: pygame.Surface,
    rect: pygame.Rect,
    reward: dict | None,
    fm,
) -> None:
    """Полная разбивка награды строками «за что — сколько» (оверлей главного меню).

    Строки выровнены по одной сетке: слева маркер и подпись, справа жирная
    сумма (для нулевых строк сумма не дублируется — всё сказано в подписи).
    """
    lines = reward_lines(reward)
    if not lines:
        draw_text(surf, fit_font(fm, "Монеты в этом бою не начислены.", 16, rect.w - 40),
                  "Монеты в этом бою не начислены.", (rect.x + 20, rect.y + 16), _TEXT_DIM)
        return
    n = len(lines)
    gap = 4
    row_h = min(32, max(24, (rect.h - 12 - (n - 1) * gap) // max(1, n)))
    total_h = n * row_h + (n - 1) * gap
    y = rect.y + max(4, (rect.h - total_h) // 2)
    row_size = 16
    for label, amount in lines:
        row = pygame.Rect(rect.x, y, rect.w, row_h)
        draw_round_panel(surf, row, fill=_ROW_FILL, border=_ROW_BORDER,
                         radius=8, width=1, shadow=False)
        if amount > 0:
            draw_coin_icon(surf, (row.x + 18, row.centery), radius=8)
            tx = row.x + 34
            label_col = _TEXT_MAIN
        else:
            pygame.draw.circle(surf, _TEXT_DIM, (row.x + 18, row.centery), 4)
            tx = row.x + 34
            label_col = _TEXT_DIM
        amt_txt = f"+{_fmt(amount)}" if amount > 0 else ""
        amt_w = 0
        if amt_txt:
            af = fit_font(fm, amt_txt, row_size, max(72, min(160, row.w // 3)), bold=True)
            amt_w = af.size(amt_txt)[0] + 28
            draw_text(surf, af, amt_txt, (row.right - 16, row.centery), COIN_RED,
                      anchor="midright")
        label_max = max(80, row.w - (tx - row.x) - amt_w - 12)
        lf = fit_font(fm, label, row_size, label_max, bold=bool(amount > 0))
        draw_text(surf, lf, label, (tx, row.centery), label_col, anchor="midleft")
        y += row_h + gap
