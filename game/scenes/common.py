# -*- coding: utf-8 -*-
"""Общие примитивы сцен главного меню, музеев, настроек и интро.

Все экранные координаты — холст 1280×720 (`config.CANVAS_W`, `config.CANVAS_H`).
Шрифты берутся из `app.fonts` (по умолчанию Pixeloid с кириллицей), темы — `current_theme(app.settings)`.
Музыка меню/настроек/музеев запускается ТОЛЬКО через `app.music.start_menu_music()` (готовый `.ogg`
`Sketchbook 2024-08-01_EXTENDED.ogg`) и никогда не стартует поверх идущего боя.
"""
from __future__ import annotations

import math

import pygame

from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

_BG_CACHE: dict[tuple, pygame.Surface] = {}


def draw_bg(surf: pygame.Surface, app, variant: str = "default") -> None:
    """Быстрая отрисовка кэшированного тёмного градиентного фона с едва видными звёздами."""
    th = current_theme(app.settings)
    bg = th["bg"]
    key = (bg, variant)
    im = _BG_CACHE.get(key)
    if im is None or im.get_size() != surf.get_size():
        w, h = surf.get_size()
        im = pygame.Surface((w, h)).convert() if surf.get_flags() == 0 else pygame.Surface((w, h))
        top = (max(0, int(bg[0] * 0.62)), max(0, int(bg[1] * 0.62)), max(0, int(bg[2] * 0.7)))
        bot = (min(255, int(bg[0] * 1.35 + 10)), min(255, int(bg[1] * 1.2 + 10)), min(255, int(bg[2] * 1.25 + 16)))
        if variant == "bar":
            top, bot = (24, 10, 38), (76, 26, 74)
        elif variant == "meadow":
            top, bot = (16, 32, 58), (40, 86, 58)
        for y in range(h):
            k = y / max(1, h - 1)
            col = (int(top[0] + (bot[0] - top[0]) * k), int(top[1] + (bot[1] - top[1]) * k), int(top[2] + (bot[2] - top[2]) * k))
            pygame.draw.line(im, col, (0, y), (w, y))
        # Мягкие рассеянные светлячки-точки на фоне (очень тонко, не шумят):
        rng_state = 12345
        for i in range(90):
            rng_state = (rng_state * 1103515245 + 12345) & 0x7FFFFFFF
            sx = rng_state % w
            rng_state = (rng_state * 1103515245 + 12345) & 0x7FFFFFFF
            sy = rng_state % h
            col_dot = (min(255, bg[0] + 34), min(255, bg[1] + 40), min(255, bg[2] + 52))
            pygame.draw.circle(im, col_dot, (sx, sy), 1 if i % 4 else 2)
        _BG_CACHE[key] = im
    surf.blit(im, (0, 0))


class BaseScene:
    """Базовый класс несложных экранов (не боя). `app.set_scene` вызывает `enter()` и `leave()`."""

    name = "scene"
    is_battle = False
    opaque_bg = True

    def __init__(self, app, title: str = "", on_back=None) -> None:
        self.app = app
        self.title = title
        self.on_back = on_back
        self.time = 0.0
        self.back_btn = Button((18, 14, 134, 48), "← Назад", self.go_back, style="dark", font_size=18, button_id="nav_back")

    # Жизненный цикл — переопределяется или расширяется через super():
    def enter(self) -> None:
        # Стандартно все меню и музеи живут под Sketchbook!
        self.app.music.start_menu_music()

    def leave(self) -> None:
        pass

    def go_back(self) -> None:
        self.app.sounds.play_synth("ui_back", volume=0.8)
        if self.on_back is not None:
            cb = self.on_back
            self.on_back = None
            cb()
        else:
            self.app.go_main_menu()

    def _common_buttons(self) -> list[Button]:
        return [self.back_btn]

    def update(self, dt: float, inp) -> None:
        self.time += dt
        handle_buttons(self._common_buttons(), self.app)
        # Esc ведёт назад (если оверлей/модалка сами не перехватывают кадр):
        if self.on_back is not None or self.esc_to_back:
            if inp.esc_pressed() and self._time_since_enter() > 0.12:
                self.go_back()

    esc_to_back = True

    def _time_since_enter(self) -> float:
        return self.time

    def draw(self, surf: pygame.Surface) -> None:
        draw_bg(surf, self.app)
        draw_round_panel(surf, (14, 10, 1252, 56), fill=current_theme(self.app.settings)["panel"],
                         border=current_theme(self.app.settings)["border"], radius=12, width=2, shadow=True)
        draw_text(surf, self.app.fonts.get("pixeloid_bold", 24), self.title, (168, 24), current_theme(self.app.settings)["text"])
        draw_buttons(surf, self._common_buttons(), self.app)


class PagedButtonsMixin:
    """Небольшой помощник для страниц «Назад стр. / След. стр.» внизу справа/слева."""

    def _init_pager(self, total_items: int, per_page: int, y: int = 668) -> None:
        self.page = 0
        self.per_page = per_page
        self.total_items = total_items
        self.pager_buttons = [
            Button((168, y - 6, 132, 40), "◀ Назад", self.prev_page, style="dark", font_size=16, button_id="pg_prev"),
            Button((1080, y - 6, 132, 40), "Вперёд ▶", self.next_page, style="dark", font_size=16, button_id="pg_next"),
        ]

    def max_page(self) -> int:
        return max(0, (self.total_items - 1) // max(1, self.per_page))

    def prev_page(self) -> None:
        if self.page > 0:
            self.page -= 1
            self.app.sounds.play_synth("ui_tab", volume=0.7)
        else:
            self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.15)

    def next_page(self) -> None:
        if self.page < self.max_page():
            self.page += 1
            self.app.sounds.play_synth("ui_tab", volume=0.7)
        else:
            self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.15)

    def _update_pager(self, inp) -> None:
        handle_buttons(self.pager_buttons, self.app)
        # Стрелки клавиатуры — по скан-кодам (работает в любой раскладке):
        if inp.scancode_pressed(pygame.KSCAN_LEFT):
            self.prev_page()
        if inp.scancode_pressed(pygame.KSCAN_RIGHT):
            self.next_page()
        self.page = max(0, min(self.max_page(), self.page))

    def _draw_pager(self, surf: pygame.Surface) -> None:
        fm = self.app.fonts
        draw_buttons(surf, self.pager_buttons, self.app)
        # Подсветка неактивных стрелок мягче не нужна — индикатор страниц показывает позицию чётко:
        draw_text(surf, fm.current(16, bold=True), f"Стр. {self.page + 1} / {self.max_page() + 1}",
                  (640, 664), current_theme(self.app.settings)["text"], anchor="midtop")


def draw_mascot_strip(surf: pygame.Surface, app, names: list[str], center: tuple[int, int], t: float) -> None:
    """Крошечная гирлянда эмоций для украшения нижней плашки меню."""
    cx, cy = center
    for i, nm in enumerate(names):
        em = app.assets.emote_surf(nm, 2)
        bob = int(round(math.sin(t * 2.6 + i * 0.7) * 5.0))
        surf.blit(em, em.get_rect(center=(cx - (len(names) - 1) * 22 + i * 44, cy + bob)))
