# -*- coding: utf-8 -*-
"""Облачка реплик над героями — ОДНА система на всю игру (бой и сюжетные сцены).

Раньше это жило только внутри `BattleScene._draw_bubbles`; теперь вынесено сюда,
чтобы погоня за Святым Сахуром (и любые будущие сцены) рисовали реплики
РОВНО так же: тот же тёмный скруглённый пузырь, та же рамка по говорящему,
тот же шрифт, отступы, перенос строк и цвет текста.

Использование (как в бою):

    lines = bubble_lines(font, text)
    bw, bh = bubble_size(font, lines)
    rect = pygame.Rect(x, y, bw, bh)
    draw_bubble(surf, rect, "Сергей", lines, font)
"""
from __future__ import annotations

import pygame

from game.core.config import SPEAKER_NAVALNIY
from game.core.utils import draw_round_panel, draw_text, wrap_text

# Геометрия пузыря (ровно те же числа, что были в бою — вид не меняем):
BUBBLE_WRAP = 248          # ширина переноса строки
BUBBLE_MAX_LINES = 3       # больше трёх строк не показываем
BUBBLE_MAX_W = 272         # максимальная ширина панели
BUBBLE_PAD_X = 22
BUBBLE_PAD_Y = 12
BUBBLE_RADIUS = 10
BUBBLE_BORDER_W = 2

BUBBLE_FILL = (22, 24, 40)
BUBBLE_TEXT = (245, 247, 255)

# Цвет рамки по говорящему (Сергей — красноватый, девушки — розовый,
# Навальный — зелёный под цвет его имени в лавке, прочие — голубой):
SPEAKER_BORDERS: dict[str, tuple[int, int, int]] = {
    "Сергей": (255, 110, 130),
    "Аня": (255, 160, 212),
    "Фам Суль": (255, 160, 212),
    "Влад": (140, 230, 255),
    SPEAKER_NAVALNIY: (150, 230, 170),
}
DEFAULT_BORDER = (140, 230, 255)


def bubble_border(who: str) -> tuple[int, int, int]:
    """Цвет рамки облачка для говорящего."""
    return SPEAKER_BORDERS.get(who, DEFAULT_BORDER)


def bubble_lines(font, text: str) -> list[str]:
    """Строки реплики (перенос по ширине пузыря, максимум три строки)."""
    return wrap_text(font, text, BUBBLE_WRAP)[:BUBBLE_MAX_LINES]


def bubble_line_height(font) -> int:
    return font.get_height() + 2


def bubble_size(font, lines: list[str]) -> tuple[int, int]:
    """Размер панели под готовые строки."""
    bw = min(BUBBLE_MAX_W, max((font.size(ln)[0] for ln in lines), default=40) + BUBBLE_PAD_X)
    bh = len(lines) * bubble_line_height(font) + BUBBLE_PAD_Y
    return bw, bh


def draw_bubble(surf: pygame.Surface, rect: pygame.Rect, who: str,
                lines: list[str], font) -> None:
    """Рисует облачко в готовом прямоугольнике (позицию считает вызывающая сцена)."""
    draw_round_panel(surf, rect, fill=BUBBLE_FILL, border=bubble_border(who),
                     radius=BUBBLE_RADIUS, width=BUBBLE_BORDER_W, shadow=True)
    lh = bubble_line_height(font)
    for i, ln in enumerate(lines):
        draw_text(surf, font, ln, (rect.centerx, rect.y + 6 + i * lh + (lh // 2 - 1)),
                  BUBBLE_TEXT, anchor="center")
