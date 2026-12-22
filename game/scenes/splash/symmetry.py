# -*- coding: utf-8 -*-
"""Вариант 7 «symmetry.»: фото Сергея отзеркаливается каждые 0.2 с, подпись изредка сменяется ником."""
from __future__ import annotations

import pygame

from game.core.config import asset
from game.scenes.splash.art import NICK, SplashVariant

APPEAR_AT = 0.244                 # первый звук трека
FLIP_EVERY = 0.2
FLIP_PHASE = 0.15                 # так смена кадра попадает на 0.35, 0.75 … и ровно на дроп 4.35
CAPTION = "symmetry."
NICK_WINDOWS = ((1.35, 1.65), (2.85, 3.15), (4.35, 4.65))     # раз в 1.5 с на 0.3 с
# Кадр 4:5 из `chill2.jpg` (1124×2560), лицо строго по центру — при отражении оно не «прыгает»
PHOTO_CROP = (4, 80, 1040, 1300)
PHOTO_HEIGHT = 540
PHOTO_TOP = 34


class SymmetryVariant(SplashVariant):
    key = "symmetry"
    title = "symmetry."

    def __init__(self, nick, rng, fonts) -> None:
        super().__init__(nick, rng, fonts)
        source = pygame.image.load(str(asset("sergey", "chill2.jpg"))).convert()
        crop = source.subsurface(pygame.Rect(PHOTO_CROP))
        width = round(PHOTO_CROP[2] * PHOTO_HEIGHT / PHOTO_CROP[3])
        normal = pygame.transform.smoothscale(crop, (width, PHOTO_HEIGHT))
        self.photos = (normal, pygame.transform.flip(normal, True, False))
        font = fonts.get("pixeloid_bold", 72)
        self.captions = {text: font.render(text, True, (255, 255, 255)) for text in (CAPTION, NICK)}

    @staticmethod
    def mirrored(t: float) -> bool:
        return int((t - FLIP_PHASE + 1e-9) // FLIP_EVERY) % 2 == 1

    @staticmethod
    def caption(t: float) -> str:
        return NICK if any(a <= t < b for a, b in NICK_WINDOWS) else CAPTION

    def draw(self, surf: pygame.Surface, t: float) -> None:
        surf.fill((0, 0, 0))
        if t < APPEAR_AT:
            return
        photo = self.photos[1 if self.mirrored(t) else 0]
        surf.blit(photo, photo.get_rect(midtop=(640, PHOTO_TOP)))
        caption = self.captions[self.caption(t)]
        surf.blit(caption, caption.get_rect(center=(640, 646)))
