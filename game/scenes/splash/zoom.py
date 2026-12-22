# -*- coding: utf-8 -*-
"""Вариант 5 «Наезд камеры»: крошечный ник растёт, наползает на экран, и камера влетает в букву «o»."""
from __future__ import annotations

import math

import pygame

from game.scenes.splash.art import DROP, SplashVariant, mix, veil

# (секунда, размер клетки ника в пикселях экрана): толчки под удары, затишье и рывок на дропе
ZOOM_KEYS = (
    (0.244, 2.0), (0.36, 3.0), (0.53, 3.4), (0.75, 5.8), (0.95, 6.4), (2.20, 8.4), (2.30, 9.8),
    (2.75, 10.4), (2.85, 11.8), (3.12, 12.2), (4.30, 13.6), (DROP + 0.12, 24.0), (4.95, 40.0), (5.45, 860.0),
)
FOCUS_MOVE = (DROP + 0.08, 4.95)          # камера переезжает к дырке в букве «o»
FACE = ((255, 255, 255), (120, 196, 255))
EDGE_DARK = (38, 52, 150)


def zoom_at(t: float) -> float:
    if t < ZOOM_KEYS[0][0]:
        return 0.0
    for (t0, z0), (t1, z1) in zip(ZOOM_KEYS, ZOOM_KEYS[1:]):
        if t < t1:
            k = (t - t0) / (t1 - t0)
            return math.exp(math.log(z0) + (math.log(z1) - math.log(z0)) * k)
    return ZOOM_KEYS[-1][1]


def glyph_hole(letter) -> tuple[float, float]:
    """Центр «дырки» внутри буквы (пустые клетки, не связанные с краем)."""
    cells = set(letter.cells)
    x0, x1, y0, y1 = letter.left, letter.right, letter.top, letter.bottom
    empty = {(x, y) for x in range(x0, x1) for y in range(y0, y1) if (x, y) not in cells}
    stack = [c for c in empty if c[0] in (x0, x1 - 1) or c[1] in (y0, y1 - 1)]
    outside = set(stack)
    while stack:
        x, y = stack.pop()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if nxt in empty and nxt not in outside:
                outside.add(nxt)
                stack.append(nxt)
    hole = empty - outside
    if not hole:
        return (x0 + x1) / 2, (y0 + y1) / 2
    return sum(x for x, _ in hole) / len(hole) + 0.5, sum(y for _, y in hole) / len(hole) + 0.5


class ZoomVariant(SplashVariant):
    key = "zoom"
    title = "Наезд камеры"

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        self.cells = [(x, y) for letter in nick.letters for x, y in letter.cells]
        self.center = (nick.cols / 2, nick.body_rows / 2)
        self.hole = glyph_hole(nick.letters[6])          # «o» из «botyara»
        self.stars = [(rng.uniform(0, math.tau), rng.uniform(0, 760), rng.uniform(0.5, 1.6)) for _ in range(190)]

    def focus(self, t: float) -> tuple[float, float]:
        a, b = FOCUS_MOVE
        k = max(0.0, min(1.0, (t - a) / (b - a)))
        k = k * k * (3 - 2 * k)
        return (self.center[0] + (self.hole[0] - self.center[0]) * k,
                self.center[1] + (self.hole[1] - self.center[1]) * k)

    def _draw_stars(self, surf, t: float) -> None:
        depth = math.log(zoom_at(t) or 1.0)
        before = math.log(zoom_at(t - 0.06) or 1.0)
        for angle, radius, speed in self.stars:
            r = (radius + depth * speed * 190) % 760
            streak = min(120.0, max(0.0, (depth - before) * speed * 190))
            c, s = math.cos(angle), math.sin(angle)
            bright = int(50 + 190 * min(1.0, r / 620))
            color = (int(bright * 0.7), int(bright * 0.8), bright)
            x, y = 640 + c * r, 360 + s * r
            size = 2 if r < 260 else 3 if r < 500 else 4
            if streak > 4:
                pygame.draw.line(surf, color, (x - c * streak, y - s * streak), (x, y), size)
            else:
                surf.fill(color, (int(x), int(y), size, size))

    def draw(self, surf: pygame.Surface, t: float) -> None:
        surf.fill((5, 6, 16))
        self._draw_stars(surf, t)
        z = zoom_at(t)
        if z <= 0:
            return
        if 3.12 <= t < DROP:                  # дрожь в тишине перед рывком
            jitter = 2.5 * (t - 3.12) / (DROP - 3.12)
        else:
            jitter = 0.0
        fx, fy = self.focus(t)
        ox = 640 - fx * z + math.sin(t * 97) * jitter
        oy = 360 - fy * z + math.cos(t * 89) * jitter
        screen = surf.get_rect()
        shadow = int(z * 0.45) if z < 90 else 0
        bevel = max(2, int(z * 0.1)) if z >= 14 else 0
        gap = max(1, int(z * 0.035)) if z >= 14 else 0
        visible = []
        for x, y in self.cells:
            rect = pygame.Rect(int(ox + x * z), int(oy + y * z), 0, 0)
            rect.width = int(ox + (x + 1) * z) - rect.x
            rect.height = int(oy + (y + 1) * z) - rect.y
            if rect.colliderect(screen):
                visible.append((rect, y))
        if shadow:
            for rect, _y in visible:
                surf.fill((26, 30, 92), rect.move(shadow, shadow))
        for rect, y in visible:
            face = self.nick.row_color(FACE, y)
            body = rect.inflate(-gap, -gap) if gap else rect
            surf.fill(face, body.clip(screen))
            if bevel:
                surf.fill(mix(face, (255, 255, 255), 0.6), (body.x, body.y, body.w, bevel))
                surf.fill(mix(face, EDGE_DARK, 0.45), (body.x, body.bottom - bevel, body.w, bevel))
                surf.fill(mix(face, EDGE_DARK, 0.3), (body.right - bevel, body.y, bevel, body.h))
        if DROP <= t < DROP + 0.3:
            veil(surf, (200, 225, 255), 170 * math.exp(-(t - DROP) * 14))
