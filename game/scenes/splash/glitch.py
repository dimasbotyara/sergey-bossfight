# -*- coding: utf-8 -*-
"""Вариант 3 «Глитч»: ник то есть, то нет, красно-зелёные сдвиги, помехи и выключение как у старого ТВ."""
from __future__ import annotations

import math
import random

try:
    import numpy as np
except ImportError:
    np = None
import pygame

from game.core.config import CANVAS_H, CANVAS_W
from game.core.utils import ease_in_cubic
from game.scenes.splash.art import DROP, SplashVariant, beat, progress, veil

SCALE = 12
# Отрезки, когда ник виден: рваные вспышки по ударам, пропажа в тишине и удар на дропе
VISIBLE = (
    (0.244, 0.31), (0.36, 0.43), (0.46, 0.49), (0.53, 0.62), (0.66, 0.69), (0.75, 1.38),
    (1.43, 1.93), (1.98, 2.20), (2.25, 2.62), (2.66, 2.70), (2.77, 3.12),
    (3.40, 3.43), (3.74, 3.79), (4.12, 4.15), (4.22, 4.26), (DROP, 5.45),
)
OFF_AT = 5.45


class GlitchVariant(SplashVariant):
    key = "glitch"
    title = "Глитч"
    own_ending = True

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        self.seed = rng.randrange(1 << 30)
        self.origin = nick.origin(SCALE, (640, 360))
        self.layers = []
        for color in ((255, 0, 40), (0, 255, 40), (0, 0, 215)):
            layer = pygame.Surface((nick.cols * SCALE, nick.rows * SCALE))
            layer.fill((0, 0, 0))
            nick.paint(layer, SCALE, (0, 0), color)
            self.layers.append(layer)
        self.noise = []
        if np is not None:
            noise = np.random.default_rng(self.seed)
            for _ in range(4):
                dots = (noise.random((320, 180)) < 0.14) * noise.integers(10, 46, (320, 180))
                rgb = np.repeat(dots[:, :, None], 3, axis=2).astype(np.uint8)
                small = pygame.surfarray.make_surface(rgb)
                self.noise.append(pygame.transform.scale(small, (CANVAS_W, CANVAS_H)))
        else:
            rnd = random.Random(self.seed)
            for _ in range(4):
                raw = bytearray(320 * 180 * 3)
                for i in range(320 * 180):
                    if rnd.random() < 0.14:
                        v = rnd.randint(10, 45)
                        raw[3 * i:3 * i + 3] = bytes((v, v, v))
                small = pygame.image.frombuffer(bytes(raw), (320, 180), "RGB")
                self.noise.append(pygame.transform.scale(small, (CANVAS_W, CANVAS_H)))
        self.scanlines = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        for y in range(0, CANVAS_H, 4):
            self.scanlines.fill((0, 0, 0, 92), (0, y, CANVAS_W, 2))
        self.stage = pygame.Surface((CANVAS_W, CANVAS_H))
        self.ghost = pygame.Surface((CANVAS_W, CANVAS_H))
        self.osd = fonts.current(27, bold=True)

    @staticmethod
    def visible(t: float) -> bool:
        return any(a <= t < b for a, b in VISIBLE)

    def draw(self, surf: pygame.Surface, t: float) -> None:
        rnd = random.Random(self.seed + int(t * 30) * 7919)
        pulse = beat(t, decay=13.0)        # короткие рывки, чтобы ник успевал читаться
        quiet = 3.12 <= t < DROP
        stage = self.stage
        stage.fill((7, 6, 11))
        stage.blit(self.noise[int(t * 24) % len(self.noise)], (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        if self.visible(t):
            self._draw_nick(stage, t, rnd, pulse)

        # Горизонтальные помехи
        for _ in range(int(3 + 10 * pulse + (9 if quiet else 0))):
            y = rnd.randrange(CANVAS_H)
            w = rnd.randrange(60, 520)
            shade = rnd.randrange(50, 150)
            stage.fill((shade, shade, shade), (rnd.randrange(-100, CANVAS_W), y, w, rnd.choice((1, 2, 2, 4))))
        if quiet:                                   # в тишине ползёт полоса трекинга
            top = int(-90 + (CANVAS_H + 90) * progress(t, 3.12, DROP))
            band = self.noise[int(t * 40) % len(self.noise)]
            for i in range(5):
                stage.blit(band, (rnd.randrange(-30, 30), top + i * 14), (0, i * 60, CANVAS_W, 12),
                           special_flags=pygame.BLEND_RGB_ADD)
            stage.fill((120, 120, 130), (0, top + 74, CANVAS_W, 3))

        if t >= 0.244:
            osd = self.osd.render("PLAY ▶", False, (232, 236, 255))
            stage.blit(osd, (52, 40))
            clock = self.osd.render(f"SP  0:00:{int(t):02d}", False, (232, 236, 255))
            stage.blit(clock, (52, CANVAS_H - 72))
        stage.blit(self.scanlines, (0, 0))

        if DROP <= t < DROP + 0.25:
            veil(stage, (255, 255, 255), 200 * math.exp(-(t - DROP) * 18))

        if t < OFF_AT:
            surf.blit(stage, (0, 0))
        else:
            self._crt_off(surf, t)

    def _draw_nick(self, stage, t, rnd, pulse) -> None:
        split = 3 + 9 * pulse + (26 * math.exp(-(t - DROP) * 10) if t >= DROP else 0)
        jx = rnd.uniform(-1, 1) * (1 + 6 * pulse)
        jy = rnd.uniform(-1, 1) * (1 + 3 * pulse)
        layers = self.layers
        w, h = layers[0].get_size()
        slam = 1.0 + 0.45 * (1 - progress(t, DROP, DROP + 0.16)) if DROP <= t < DROP + 0.16 else 1.0
        if slam != 1.0:
            layers = [pygame.transform.scale(layer, (int(w * slam), int(h * slam))) for layer in layers]
        x = 640 - layers[0].get_width() / 2
        y = self.origin[1] - (layers[0].get_height() - h) / 2
        ghost = self.ghost
        ghost.fill((0, 0, 0))
        for layer, dx, dy in zip(layers, (-split, split, 0), (jy, -jy, 0)):
            ghost.blit(layer, (int(x + jx + dx), int(y + dy)), special_flags=pygame.BLEND_RGB_ADD)

        if pulse > 0.35 or rnd.random() < 0.12:     # разрезаем картинку и сдвигаем полосы
            for _ in range(rnd.randint(1, 2 + int(3 * pulse))):
                band_y = int(y) + rnd.randrange(-20, h + 20)
                band = pygame.Rect(0, band_y, CANVAS_W, rnd.randint(6, 18)).clip(ghost.get_rect())
                if band.height <= 0:
                    continue
                strip = ghost.subsurface(band).copy()
                ghost.fill((0, 0, 0), band)
                ghost.blit(strip, (int(rnd.uniform(-1, 1) * (16 + 34 * pulse)), band.y))
        stage.blit(ghost, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def _crt_off(self, surf: pygame.Surface, t: float) -> None:
        surf.fill((0, 0, 0))
        squeeze = ease_in_cubic(progress(t, OFF_AT, OFF_AT + 0.11))
        height = max(4, int(CANVAS_H * (1 - squeeze)))
        width = CANVAS_W if t < OFF_AT + 0.11 else int(CANVAS_W * (1 - progress(t, OFF_AT + 0.11, OFF_AT + 0.2)))
        if width <= 4:
            return
        image = pygame.transform.smoothscale(self.stage, (width, height))
        glow = int(215 * squeeze)
        image.fill((glow, glow, glow), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(image, image.get_rect(center=(640, 360)))
