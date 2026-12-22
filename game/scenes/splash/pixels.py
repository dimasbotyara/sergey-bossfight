# -*- coding: utf-8 -*-
"""Вариант 2 «Пиксельная сборка»: экран распадается на пиксели, и на дропе они слетаются в ник."""
from __future__ import annotations

import math

import pygame

from game.core.config import CANVAS_H, CANVAS_W
from game.scenes.splash.art import (DROP, SplashVariant, beat, blurred_glow,
                                    mix, progress, veil)

SCALE = 12
SUB = SCALE // 2                  # каждая клетка ника — из 4 пикселей
CENTER = (640, 360)
FINAL = ((120, 255, 244), (255, 96, 204))
MOSAIC = ((44, 20, 84), (92, 34, 130), (26, 64, 142), (0, 130, 170),
          (196, 44, 138), (240, 160, 60), (58, 200, 190), (112, 76, 214))
WAVES = ((0.244, 0.25), (0.36, 0.45), (0.45, 0.62), (0.53, 0.80), (0.75, 1.0))


class PixelsVariant(SplashVariant):
    key = "pixels"
    title = "Пиксельная сборка"

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        self.origin = nick.origin(SCALE, CENTER)
        ox, oy = self.origin
        targets = [
            (ox + x * SCALE + dx + SUB / 2, oy + y * SCALE + dy + SUB / 2, nick.row_color(FINAL, y))
            for letter in nick.letters for x, y in letter.cells
            for dx in (0, SUB) for dy in (0, SUB)
        ]
        self.cell = int(math.sqrt(CANVAS_W * CANVAS_H / len(targets)))
        cols, rows = math.ceil(CANVAS_W / self.cell), math.ceil(CANVAS_H / self.cell)
        cells = [(c, r) for r in range(rows) for c in range(cols)]
        rng.shuffle(cells)
        self.particles = []
        for k, (c, r) in enumerate(cells):
            tx, ty, color = targets[k] if k < len(targets) else rng.choice(targets)
            sx, sy = (c + 0.5) * self.cell, (r + 0.5) * self.cell
            share = (k + 0.5) / len(cells)
            appear = next(at for at, upto in WAVES if share <= upto) + rng.uniform(0.0, 0.05)
            swirl = rng.uniform(0.22, 0.55)
            dx, dy = tx - sx, ty - sy
            ctrl = ((sx + tx) / 2 - dy * swirl, (sy + ty) / 2 + dx * swirl)
            depart = rng.uniform(2.95, 3.75)
            arrive = DROP - rng.uniform(0.0, 0.12)
            self.particles.append((sx, sy, ctrl[0], ctrl[1], tx, ty, color, c, r, appear, depart, arrive))
        self.sparks = [(rng.choice(targets), rng.uniform(-430, 430), rng.uniform(-380, 260)) for _ in range(90)]
        self._glow = self._build_glow()

    def _build_glow(self) -> list[pygame.Surface]:
        pad = 60
        shape = pygame.Surface((self.nick.cols * SCALE + pad * 2, self.nick.rows * SCALE + pad * 2))
        shape.fill((0, 0, 0))
        self.nick.paint(shape, SCALE, (pad, pad), (70, 130, 255))
        glow = blurred_glow(shape, 16)
        levels = []
        for i in range(1, 7):
            level = glow.copy()
            level.fill((i * 42, i * 42, i * 42), special_flags=pygame.BLEND_RGB_MULT)
            levels.append(level)
        self._glow_pos = (round(self.origin[0]) - pad, round(self.origin[1]) - pad)
        return levels

    def _plasma(self, c: int, r: int, t: float) -> tuple[int, int, int]:
        v = math.sin(c * 0.33 + t * 2.3) + math.sin(r * 0.47 - t * 1.7) + math.sin((c + r) * 0.21 + t * 1.2)
        return MOSAIC[int((v + 3.0) / 6.001 * len(MOSAIC))]

    def draw(self, surf: pygame.Surface, t: float) -> None:
        surf.fill((8, 5, 18))
        solid = t >= DROP + 0.28
        if t >= DROP:
            level = 2.6 + 2.6 * beat(t) + math.sin(t * 9) * 0.6
            glow = self._glow[max(0, min(5, int(level)))]
            surf.blit(glow, self._glow_pos, special_flags=pygame.BLEND_RGB_ADD)

        if solid:
            self.nick.paint(surf, SCALE, self.origin, FINAL)
        else:
            self._draw_particles(surf, t)

        # Блик по буквам на ударах после дропа
        for start in (4.73, 5.09):
            if start <= t < start + 0.3:
                band = self.origin[0] - 120 + (self.nick.cols * SCALE + 240) * progress(t, start, start + 0.3)
                for letter in self.nick.letters:
                    for x, y in letter.cells:
                        px, py = self.origin[0] + x * SCALE, self.origin[1] + y * SCALE
                        if abs(px + (py - self.origin[1]) * 0.7 - band) < 34:
                            surf.fill(mix(self.nick.row_color(FINAL, y), (255, 255, 255), 0.8),
                                      (round(px), round(py), SCALE, SCALE))

        if DROP <= t < DROP + 0.75:
            tau = t - DROP
            size = max(1, int(9 * (1 - tau / 0.75)))
            for (x, y, color), vx, vy in self.sparks:
                surf.fill(mix(color, (255, 255, 255), 0.45),
                          (int(x + vx * tau), int(y + vy * tau + 380 * tau * tau), size, size))
            veil(surf, (210, 240, 255), 190 * math.exp(-tau * 14))

    def _draw_particles(self, surf: pygame.Surface, t: float) -> None:
        pulse = beat(t)
        gap = 1.0 + 5.0 * pulse + (4.0 if t >= 2.25 else 0.0)
        full = self.cell - gap
        punch = 1.0 + 0.16 * math.exp(-(t - DROP) * 13) if t >= DROP else 1.0
        boost = 0.35 * max(0.0, 1.0 - (t - 0.75) * 4) if t >= 0.75 else 0.0
        for sx, sy, cx, cy, tx, ty, final, c, r, appear, depart, arrive in self.particles:
            if t < appear:
                continue
            if t < depart:
                color = self._plasma(c, r, t)
                jitter = 3.0 * pulse
                x = sx + math.sin(t * 31 + c * 1.7) * jitter
                y = sy + math.cos(t * 29 + r * 1.3) * jitter
                size = full
                pop = progress(t, appear, appear + 0.08)
                if pop < 1.0:
                    color, size = mix((255, 255, 255), color, pop), full * (0.4 + 0.6 * pop)
                elif boost:
                    color = mix(color, (255, 255, 255), boost)
            elif t < arrive:
                p = progress(t, depart, arrive)
                e = p * p * (1.6 - 0.6 * p)      # разгон к финишу
                u = 1.0 - e
                x = u * u * sx + 2 * u * e * cx + e * e * tx
                y = u * u * sy + 2 * u * e * cy + e * e * ty
                size = full + (SUB - full) * min(1.0, e * 1.7)
                color = mix(self._plasma(c, r, t), final, e)
            else:
                x, y, size, color = tx, ty, SUB, final
                if punch != 1.0:
                    x = CENTER[0] + (x - CENTER[0]) * punch
                    y = CENTER[1] + (y - CENTER[1]) * punch
                    size = SUB * punch
            s = max(1, round(size))
            surf.fill(color, (round(x - s / 2), round(y - s / 2), s, s))
