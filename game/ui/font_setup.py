# -*- coding: utf-8 -*-
"""Модальный выбор шрифта при первом запуске (после настройки звука, до вопроса об обучении)."""
from __future__ import annotations

import pygame

from game.core.utils import draw_round_panel, draw_text
from game.ui.modal_anim import draw_animated_panel
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

FONT_CHOICES: tuple[tuple[str, str, str], ...] = (
    ("pixeloid", "Pixeloid Sans", "Пиксельный шрифт по умолчанию"),
    ("fira_code", "Fira Code", "Моноширинный, как в редакторе кода"),
)

PREVIEW_LINES = (
    "Сергей: Боссфайт",
    "из чата",
    "0123456789",
    "АБВГДЕЖЗИЙ",
)


class FontSetupOverlay:
    """Окно выбора шрифта интерфейса с живым превью обоих вариантов."""

    def __init__(self, app, on_done=None) -> None:
        self.app = app
        self.on_done = on_done
        self.closed = False
        self.time = 0.0
        self.open_t = 0.0
        self.open_duration = 0.34
        self.selected = str(app.settings.get("font_id", "pixeloid"))
        if self.selected not in ("pixeloid", "fira_code"):
            self.selected = "pixeloid"
        self._preview_cache: dict[str, pygame.Surface] = {}
        self._veil: pygame.Surface | None = None

        self.panel_rect = pygame.Rect(140, 44, 1000, 632)
        # Карточки опущены ниже подписи «Нажми на карточку…», чтобы не залезать на неё.
        self.card_rects: dict[str, pygame.Rect] = {
            "pixeloid": pygame.Rect(180, 172, 450, 320),
            "fira_code": pygame.Rect(650, 172, 450, 320),
        }
        self.buttons: list[Button] = [
            Button((490, 560, 300, 46), "Продолжить", self.confirm, style="accent", font_size=18),
        ]

    # ------------------------------------------------------------------ выбор
    def choose(self, font_id: str) -> None:
        if font_id not in ("pixeloid", "fira_code"):
            return
        self.selected = font_id
        # Шрифт применяется сразу: FontManager/current читают настройку вживую.
        self.app.settings.set("font_id", font_id)
        self._preview_cache.clear()

    def confirm(self) -> None:
        if self.closed:
            return
        self.app.settings.set("font_setup_done", True)
        self.app.sounds.play_synth("ui_click", volume=0.85, category="ui")
        self.closed = True
        if callable(self.on_done):
            self.on_done()

    def skip(self) -> None:
        """Пропустить выбор: шрифт останется по умолчанию, но окно больше не покажется."""
        if self.closed:
            return
        self.app.settings.set("font_setup_done", True)
        self.closed = True
        if callable(self.on_done):
            self.on_done()

    # ------------------------------------------------------------------ превью
    def _preview_surface(self, font_id: str) -> pygame.Surface:
        cached = self._preview_cache.get(font_id)
        if cached is not None:
            return cached
        font = self.app.fonts.get(font_id, 26)
        line_h = 34
        surf = pygame.Surface((410, line_h * len(PREVIEW_LINES)), pygame.SRCALPHA)
        for i, line in enumerate(PREVIEW_LINES):
            img = font.render(line, True, (232, 228, 220))
            surf.blit(img, (6, 6 + i * line_h))
        self._preview_cache[font_id] = surf
        return surf

    # ------------------------------------------------------------------ события
    def update(self, dt: float, inp=None) -> None:
        self.time += dt
        self.open_t = min(self.open_duration + 1.0, self.open_t + max(0.0, float(dt)))
        if inp is None:
            return
        if inp.mouse_pressed(1):
            for font_id, rect in self.card_rects.items():
                if rect.collidepoint(inp.mouse_pos):
                    self.choose(font_id)
                    return
        handle_buttons(self.buttons, self.app)
        for key, _sc, _uni in getattr(inp, "key_presses", []):
            if key == pygame.K_1:
                self.choose("pixeloid")
            elif key == pygame.K_2:
                self.choose("fira_code")
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.confirm()
            elif key == pygame.K_ESCAPE:
                self.skip()

    # ------------------------------------------------------------------ отрисовка
    def draw(self, surface: pygame.Surface) -> None:
        draw_animated_panel(
            surface,
            self.panel_rect,
            self.open_t,
            self.open_duration,
            self._draw_content,
            veil_alpha=190,
            veil_color=(4, 4, 12),
            start_scale=0.86,
            slide_y=24.0,
            overshoot=1.5,
            cache_key=self,
        )

    def _draw_content(self, surface: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        draw_round_panel(surface, self.panel_rect, fill=th["panel"], border=th["accent2"], radius=18, width=3, shadow=True)

        draw_text(
            surface,
            fm.current(46, bold=True),
            "Выбери шрифт",
            (self.panel_rect.centerx, self.panel_rect.y + 22),
            th["text"],
            anchor="midtop",
        )
        draw_text(
            surface,
            fm.current(18),
            "Нажми на карточку, чтобы применить шрифт сразу.",
            (self.panel_rect.centerx, self.panel_rect.y + 88),
            th["muted"],
            anchor="midtop",
        )

        for font_id, title, subtitle in FONT_CHOICES:
            rect = self.card_rects[font_id]
            selected = self.selected == font_id
            border = th["accent"] if selected else th["border"]
            draw_round_panel(
                surface,
                rect,
                fill=(24, 28, 36),
                border=border,
                radius=16,
                width=3 if selected else 1,
            )
            draw_text(surface, fm.current(26, bold=True), title, (rect.x + 26, rect.y + 22), th["text"])
            draw_text(surface, fm.current(15), subtitle, (rect.x + 26, rect.y + 58), th["muted"])
            surface.blit(self._preview_surface(font_id), (rect.x + 20, rect.y + 96))
            if selected:
                draw_text(
                    surface,
                    fm.current(16, bold=True),
                    "выбрано",
                    (rect.x + rect.w - 26, rect.y + 26),
                    th["accent"],
                    anchor="topright",
                )

        draw_buttons(surface, self.buttons, self.app)
