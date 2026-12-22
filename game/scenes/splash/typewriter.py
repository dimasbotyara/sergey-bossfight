# -*- coding: utf-8 -*-
"""Вариант 6 «Печатная машинка»: буквы по одной падают с тупым стуком, на дропе ник вспыхивает и глючит."""
from __future__ import annotations

import math
import random

import pygame

from game.scenes.splash.art import (DROP, SplashVariant, beat, blurred_glow,
                                    shake, veil)

SCALE = 12
# Приземления под удары трека, в тишине — равномерно; после последнего стука — пауза до дропа
LANDINGS = (0.36, 0.53, 0.75, 1.10, 1.45, 1.80, 2.25, 2.55, 2.83, 3.20, 3.55, 3.90)
FALL = 0.2
INK = ((200, 200, 208), (140, 140, 156))
LIT = ((255, 255, 255), (255, 186, 232))
BURSTS = ((DROP, DROP + 0.28), (4.73, 4.85), (5.09, 5.21), (5.30, 5.42))


class TypewriterVariant(SplashVariant):
    key = "typewriter"
    title = "Печатная машинка"

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        self.seed = rng.randrange(1 << 30)
        self.origin = nick.origin(SCALE, (640, 360))
        self.dust = [[(rng.uniform(-190, 190), rng.uniform(-230, -20), rng.randint(3, 7)) for _ in range(12)]
                     for _ in nick.letters]
        pad = 80
        shape = pygame.Surface((nick.cols * SCALE + pad * 2, nick.rows * SCALE + pad * 2))
        shape.fill((0, 0, 0))
        nick.paint(shape, SCALE, (pad, pad), (255, 70, 190))
        glow = blurred_glow(shape, 20)
        self.glow_levels = []
        for i in range(1, 9):
            level = glow.copy()
            level.fill((i * 32 - 1,) * 3, special_flags=pygame.BLEND_RGB_MULT)
            self.glow_levels.append(level)
        self.glow_pos = (round(self.origin[0]) - pad, round(self.origin[1]) - pad)

    def sound_cues(self):
        return [(at, "intro_thud", 0.8) for at in LANDINGS]   # 1.0 местами клиппит вместе с треком

    def draw(self, surf: pygame.Surface, t: float) -> None:
        surf.fill((0, 0, 0))
        rnd = random.Random(self.seed + int(t * 30) * 101)
        sx, sy = shake(t, [(at, 5.0) for at in LANDINGS] + [(DROP, 20.0)])
        lit = t >= DROP
        burst = any(a <= t < b for a, b in BURSTS)
        ox, oy = self.origin[0] + sx, self.origin[1] + sy
        floor = oy + self.nick.body_rows * SCALE

        if lit:
            level = 3.2 + 3.0 * beat(t) + 0.8 * math.sin(t * 23)
            surf.blit(self.glow_levels[max(0, min(7, int(level)))], (self.glow_pos[0] + sx, self.glow_pos[1] + sy),
                      special_flags=pygame.BLEND_RGB_ADD)

        twitch = int(t * 9) * 5 % 12 if lit else -1      # «дёргается»: по одной букве
        for letter in self.nick.letters:
            i = letter.index
            land = LANDINGS[i]
            if t < land - FALL:
                continue
            rect = self.nick.letter_rect(letter, SCALE, (ox, oy))
            img = self.nick.letter_surface(letter, SCALE, LIT if lit else INK)
            if t < land:
                p = (t - (land - FALL)) / FALL
                surf.blit(img, rect.move(0, -int((rect.bottom + 20) * (1 - p * p))))
                continue
            dx = dy = 0
            tau = t - land
            if tau < 0.13:                           # приплюснуло об «бумагу»
                s = math.sin(math.pi * tau / 0.13) * 0.3
                body = self.nick.body_rows * SCALE
                img = pygame.transform.scale(img, (int(rect.w * (1 + s)), int(rect.h * (1 - s))))
                rect = img.get_rect(midtop=(rect.centerx, rect.y + int(body * s)))
            if burst:
                dx, dy = rnd.randint(-10, 10), rnd.randint(-5, 5)
                for color, shift in (((255, 0, 60), -8), ((0, 220, 255), 8)):
                    ghost = self.nick.letter_surface(letter, SCALE, color)
                    surf.blit(ghost, rect.move(dx + shift, dy), special_flags=pygame.BLEND_RGB_ADD)
            elif i == twitch and int(t * 27) % 2:
                dx, dy = rnd.choice((-5, 5)), rnd.choice((-3, 3))
            surf.blit(img, rect.move(dx, dy))

            if tau < 0.45:                           # пыль от удара
                k = 1 - tau / 0.45
                for vx, vy, size in self.dust[i]:
                    s = max(1, int(size * k))
                    shade = int(60 + 130 * k)
                    surf.fill((shade, shade, shade),
                              (int(rect.centerx + vx * tau), int(floor + vy * tau + 520 * tau * tau), s, s))

        # Курсор печатной машинки под следующей буквой
        pending = next((i for i, at in enumerate(LANDINGS) if t < at - FALL), None)
        if pending is not None and int(t * 5) % 2 == 0:
            rect = self.nick.letter_rect(self.nick.letters[pending], SCALE, (ox, oy))
            surf.fill((170, 170, 180), (rect.x, int(floor) + 10, rect.w, 7))

        if burst:                                    # горизонтальные разрывы картинки
            for _ in range(3):
                band = pygame.Rect(0, rnd.randint(int(oy) - 20, int(floor) + 20), 1280, rnd.randint(4, 12))
                band = band.clip(surf.get_rect())
                strip = surf.subsurface(band).copy()
                surf.fill((0, 0, 0), band)
                surf.blit(strip, (rnd.randint(-30, 30), band.y))
        if lit and t < DROP + 0.4:
            veil(surf, (255, 255, 255), 255 * math.exp(-(t - DROP) * 11))
