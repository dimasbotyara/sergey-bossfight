# -*- coding: utf-8 -*-
"""Первичное меню «Спрайты димаса ботяры с ранами» (после выбора звука и шрифта, до вопроса об обучении).

По умолчанию кровь ВЫКЛЮЧЕНА: справа превью с обычным димасом ботярой. Как только игрок
включает кровь, превью каждые 0.5 с прощёлкивает все варианты спрайта с ранами
(`dimas_idle_anim_hp10..hp90`) и подбрасывает частицы крови — так сразу видно, что будет в бою.
"""
from __future__ import annotations

import math
import random

import pygame

from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.ui.modal_anim import draw_animated_panel
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons

# Шаги того же порядка, что и в `sprite_lib.BOB_BLOOD_STEPS` (проценты оставшегося HP).
BLOOD_PREVIEW_STEPS: tuple[int, ...] = (90, 80, 70, 60, 50, 40, 30, 20, 10)
BLOOD_PREVIEW_INTERVAL = 0.5         # раз в 0.5 с — следующий вариант спрайта и брызги
BLOOD_PREVIEW_SCALE = 5              # кадр 16×32 в спрайте библиотеки -> ~185×280 px

BLOOD_COLORS = ((150, 12, 24), (188, 20, 34), (118, 8, 18), (214, 46, 54))


class _Drop:
    """Капля в координатах панели превью (не в мире — сцена меню рисует сама)."""

    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color")

    def __init__(self, x, y, vx, vy, life, size, color) -> None:
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = max(0.05, life)
        self.size = size
        self.color = color


class BloodSetupOverlay:
    """Окно выбора спрайтов с ранами с живым превью димаса ботяры."""

    def __init__(self, app, on_done=None) -> None:
        self.app = app
        self.on_done = on_done
        self.closed = False
        self.time = 0.0
        self.open_t = 0.0
        self.open_duration = 0.34
        self.enabled = bool(app.settings.get("show_blood", False))
        self._rng = random.Random()

        # Превью: циклический перебор вариантов урона + собственные частицы крови.
        self._step_i = 0
        self._cycle_t = 0.0
        self._drops: list[_Drop] = []
        self._scale_cache: dict[tuple, pygame.Surface] = {}

        self.panel_rect = pygame.Rect(140, 44, 1000, 632)
        self.card_rects: dict[str, pygame.Rect] = {
            "off": pygame.Rect(180, 176, 460, 150),
            "on": pygame.Rect(180, 342, 460, 150),
        }
        self.preview_rect = pygame.Rect(676, 158, 444, 386)
        self.buttons: list[Button] = [
            Button((490, 566, 300, 46), "Продолжить", self.confirm, style="accent", font_size=18,
                   button_id="blood_setup_ok"),
        ]

    # ------------------------------------------------------------------ выбор
    def choose(self, enabled: bool) -> None:
        """Включить/выключить кровь (настройка применяется сразу и сохраняется)."""
        self.enabled = bool(enabled)
        self.app.settings.set("show_blood", self.enabled)
        self.app.sounds.play_synth("ui_toggle", volume=0.85)
        self._cycle_t = 0.0
        self._step_i = 0
        self._drops.clear()
        if self.enabled:
            self._spawn_drops(count=14)

    def confirm(self) -> None:
        if self.closed:
            return
        self.app.settings.set("blood_setup_done", True)
        self.app.sounds.play_synth("ui_click", volume=0.85, category="ui")
        self.closed = True
        if callable(self.on_done):
            self.on_done()

    def skip(self) -> None:
        """Пропустить: настройка остаётся как есть (по умолчанию кровь выключена)."""
        if self.closed:
            return
        self.app.settings.set("blood_setup_done", True)
        self.closed = True
        if callable(self.on_done):
            self.on_done()

    # ------------------------------------------------------------------ превью
    def _preview_sprite(self) -> pygame.Surface:
        """Кадр димаса для превью: обычный (кровь выкл) или раненый по шагу цикла."""
        a = self.app.assets
        ratio = None if not self.enabled else BLOOD_PREVIEW_STEPS[self._step_i] / 100.0
        frame = a.bob_sprite("down", False, self.time, blood_ratio=ratio)
        key = (id(frame), BLOOD_PREVIEW_SCALE)
        cached = self._scale_cache.get(key)
        if cached is None:
            if len(self._scale_cache) > 48:
                self._scale_cache.clear()
            cached = pygame.transform.scale(
                frame, (frame.get_width() * BLOOD_PREVIEW_SCALE, frame.get_height() * BLOOD_PREVIEW_SCALE)
            )
            self._scale_cache[key] = cached
        return cached

    def _sprite_anchor(self) -> tuple[int, int]:
        """Точка «стоп» димаса внутри панели превью."""
        return self.preview_rect.centerx, self.preview_rect.bottom - 44

    def _spawn_drops(self, count: int) -> None:
        """Брызги из области торса/ран — по центру превью, а не под ногами."""
        ax, ay = self._sprite_anchor()
        y = ay - self._preview_sprite().get_height() * 0.55
        for _ in range(int(count)):
            ang = self._rng.uniform(-math.pi * 0.88, -math.pi * 0.12)
            sp = self._rng.uniform(0.4, 1.2) * 230.0
            self._drops.append(_Drop(
                ax + self._rng.uniform(-22.0, 22.0), y + self._rng.uniform(-18.0, 12.0),
                math.cos(ang) * sp, math.sin(ang) * sp,
                self._rng.uniform(0.35, 0.7), self._rng.uniform(2.0, 4.2),
                self._rng.choice(BLOOD_COLORS),
            ))

    def _update_preview(self, dt: float) -> None:
        if self.enabled:
            self._cycle_t += dt
            while self._cycle_t >= BLOOD_PREVIEW_INTERVAL:
                self._cycle_t -= BLOOD_PREVIEW_INTERVAL
                self._step_i = (self._step_i + 1) % len(BLOOD_PREVIEW_STEPS)
                self._spawn_drops(count=10)
        for d in self._drops:
            d.life -= dt
            d.vx *= max(0.0, 1.0 - 1.2 * dt)
            d.vy *= max(0.0, 1.0 - 1.2 * dt)
            d.vy += 620.0 * dt
            d.x += d.vx * dt
            d.y += d.vy * dt
        self._drops = [d for d in self._drops if d.life > 0 and d.y < self.preview_rect.bottom + 40]

    # ------------------------------------------------------------------ события
    def update(self, dt: float, inp=None) -> None:
        self.time += dt
        self.open_t = min(self.open_duration + 1.0, self.open_t + max(0.0, float(dt)))
        self._update_preview(max(0.0, float(dt)))
        if inp is None:
            return
        if inp.mouse_pressed(1):
            for value, rect in self.card_rects.items():
                if rect.collidepoint(inp.mouse_pos):
                    self.choose(value == "on")
                    return
        handle_buttons(self.buttons, self.app)
        for key, _sc, _uni in getattr(inp, "key_presses", []):
            if key == pygame.K_1:
                self.choose(False)
            elif key == pygame.K_2:
                self.choose(True)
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

        title = "Спрайты димаса ботяры с ранами"
        draw_text(surface, fit_font(fm, title, 46, self.panel_rect.w - 80, bold=True),
                  title, (self.panel_rect.centerx, self.panel_rect.y + 22), th["text"], anchor="midtop")
        draw_text(
            surface, fm.current(18),
            "Как димас ботяра выглядит, когда получает урон. Поменять можно в настройках.",
            (self.panel_rect.centerx, self.panel_rect.y + 88), th["muted"], anchor="midtop",
        )

        cards = (
            ("off", "Без ран", "Димас без ран и брызг — обычный вид.", False),
            ("on", "С ранами", "Спрайты димаса ботяры с ранами и брызги при уроне.", True),
        )
        for key, title, desc, value in cards:
            rect = self.card_rects[key]
            selected = self.enabled is value
            draw_round_panel(
                surface, rect,
                fill=(24, 28, 36) if not selected else (34, 26, 32),
                border=th["accent"] if selected else th["border"],
                radius=16, width=3 if selected else 1,
            )
            draw_text(surface, fm.current(26, bold=True), title, (rect.x + 26, rect.y + 20), th["text"])
            draw_text_lines(surface, fm.current(15), desc, (rect.x + 26, rect.y + 60), rect.w - 52,
                            color=th["muted"], line_height=21, max_lines=3)
            if selected:
                draw_text(surface, fm.current(16, bold=True), "выбрано",
                          (rect.right - 26, rect.y + 24), th["accent"], anchor="topright")

        self._draw_preview(surface, th, fm)
        draw_buttons(surface, self.buttons, self.app)

    def _draw_preview(self, surface: pygame.Surface, th: dict, fm) -> None:
        pr = self.preview_rect
        draw_round_panel(surface, pr, fill=(18, 22, 30), border=th["border"], radius=16, width=2)
        draw_text(surface, fm.current(14, bold=True), "ПРЕВЬЮ", (pr.x + 18, pr.y + 14), th["accent2"])

        sprite = self._preview_sprite()
        ax, ay = self._sprite_anchor()
        rect = sprite.get_rect(midbottom=(ax, ay))
        # Тень под ногами: спрайт не должен «висеть» в воздухе.
        shadow = pygame.Surface((int(sprite.get_width() * 0.8), 16), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (10, 12, 18, 120), shadow.get_rect())
        surface.blit(shadow, shadow.get_rect(center=(ax, ay + 2)))
        surface.blit(sprite, rect)

        # Частицы крови — только внутри панели превью.
        if self._drops:
            clip = surface.get_clip()
            surface.set_clip(pr.inflate(-6, -6))
            for d in self._drops:
                lr = max(0.0, min(1.0, d.life / d.max_life))
                rad = max(1, int(round(d.size * (0.55 + 0.45 * lr))))
                pygame.draw.circle(surface, d.color, (int(d.x), int(d.y)), rad)
            surface.set_clip(clip)

        if self.enabled:
            pct = BLOOD_PREVIEW_STEPS[self._step_i]
            caption = f"урон: осталось {pct}% HP"
            color = (255, 156, 164)
        else:
            caption = "обычный димас ботяра"
            color = th["muted"]
        draw_text(surface, fm.current(15), caption, (pr.centerx, pr.bottom - 24), color, anchor="midbottom")
