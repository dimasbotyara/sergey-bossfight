# -*- coding: utf-8 -*-
"""Единый экран паузы — один и тот же вид, раскладка и элементы, что в основной игре.

Используется и в бою, и в сюжете (День 1), и в погоне в лесу. Отличаются только
заголовок, сноска и обратные вызовы кнопок (Продолжить/Заново/Настройки/Меню).
Никаких отдельных «похожих, но своих» реализаций не заводим — только этот модуль.
"""
from __future__ import annotations

import pygame

from game.core.utils import draw_bar, draw_round_panel, draw_text
from game.ui.modal_anim import draw_animated_panel
from game.ui.widgets import Button, draw_buttons, handle_buttons

# Точные координаты боевой паузы (кадровая раскладка основного меню игры):
PANEL_RECT = pygame.Rect(400, 96, 480, 560)
BUTTON_RECTS = ((440, 186, 400, 48), (440, 252, 400, 48), (440, 318, 400, 48), (440, 384, 400, 48))
BUTTON_STYLES = ("primary", "normal", "normal", "danger")
BUTTON_FONT_SIZES = (20, 18, 17, 17)
TITLE_POS = (640, 118)
FOOTNOTE_POS = (640, 618)
VOL_LABEL_POS = (640, 546)
VOL_BAR_RECT = (544, 572, 192, 12)
VOL_MINUS_RECT = (446, 546, 56, 42)
VOL_PLUS_RECT = (778, 546, 56, 42)

PALETTE = {
    "fill": (26, 28, 50),
    "border": (130, 216, 255),
    "title": (160, 230, 255),
    "footnote": (195, 210, 245),
    "vol_text": (232, 238, 255),
    "vol_fill": (120, 226, 255),
    "vol_bg": (42, 48, 76),
    "veil": (12, 14, 28),
}


def make_pause_buttons(callbacks, labels, button_ids) -> list[Button]:
    """Строит 4 кнопки паузы в точности как в боевой паузе (позиции/стили/шрифты)."""
    assert len(callbacks) == len(labels) == len(button_ids) == 4
    return [
        Button(rect, label, cb, style=style, font_size=fs, button_id=bid)
        for rect, label, cb, style, fs, bid in zip(
            BUTTON_RECTS, labels, callbacks, BUTTON_STYLES, BUTTON_FONT_SIZES, button_ids)
    ]


class PauseVolume:
    """Строка громкости в паузе: −/+, процент и бар (та же, что в боевой паузе)."""

    def __init__(self, app) -> None:
        self.app = app
        self.minus = Button(VOL_MINUS_RECT, "−", lambda: self.adjust(-0.1), font_size=24,
                            button_id="pause_vol_down")
        self.plus = Button(VOL_PLUS_RECT, "+", lambda: self.adjust(0.1), font_size=24,
                           button_id="pause_vol_up")

    def adjust(self, delta: float) -> None:
        self.app.settings.adjust("master_volume", delta, 0.0, 1.0)
        try:
            self.app.music._apply_volume()
        except Exception:
            pass

    def handle(self) -> None:
        handle_buttons([self.minus, self.plus], self.app)

    def draw(self, surf: pygame.Surface) -> None:
        fm = self.app.fonts
        value = float(self.app.settings.get("master_volume", 0.85))
        draw_text(surf, fm.current(15, bold=True), "Громкость: {:.0f}%".format(value * 100),
                  VOL_LABEL_POS, PALETTE["vol_text"], anchor="midtop")
        draw_bar(surf, VOL_BAR_RECT, value, PALETTE["vol_fill"], PALETTE["vol_bg"],
                 border=PALETTE["vol_fill"], radius=5, border_w=1)
        draw_buttons(surf, [self.minus, self.plus], self.app)


def draw_pause_overlay(surf: pygame.Surface, app, buttons, vol_row: PauseVolume, *,
                       title: str, footnote: str, anim_t: float, anim_dur: float) -> None:
    """Рисует единую паузу: тёмная вуаль + анимированная панель с кнопками и громкостью."""
    panel = PANEL_RECT

    def _draw_body(dst: pygame.Surface) -> None:
        draw_round_panel(dst, panel, fill=PALETTE["fill"], border=PALETTE["border"],
                         radius=18, width=3, shadow=True)
        draw_text(dst, app.fonts.current(28, bold=True), title, TITLE_POS,
                  PALETTE["title"], anchor="center")
        draw_buttons(dst, buttons, app)
        vol_row.draw(dst)
        draw_text(dst, app.fonts.current(14), footnote, FOOTNOTE_POS,
                  PALETTE["footnote"], anchor="center")

    draw_animated_panel(surf, panel, float(anim_t), float(anim_dur), _draw_body,
                        veil_alpha=176, veil_color=PALETTE["veil"],
                        start_scale=0.88, slide_y=20.0, overshoot=1.4,
                        cache_key=(title, footnote, vol_row))
