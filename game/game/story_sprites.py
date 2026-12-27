# -*- coding: utf-8 -*-
"""Спрайты для сюжетки: слабый Сергей (assets/sergey/weak/) и сильный (assets/sergey/).

Система листа — ровно как у димаса ботяры: 16×32 кадры, 24 кадра на лист,
группы направлений right=(0..6), up=(6..12), left=(12..18), down=(18..24).
Отличаются только сами картинки.
"""
from __future__ import annotations

import pygame

from game.core.config import asset

# Высота кадра в игровом мире (как у BOB_FRAME_H в sprite_lib).
SERGEY_FRAME_H = 56

_GROUPS = {"right": (0, 6), "up": (6, 12), "left": (12, 18), "down": (18, 24)}


def _slice_strip(path, cw: int = 16, ch: int = 32) -> list[pygame.Surface]:
    try:
        sheet = pygame.image.load(str(path)).convert_alpha()
    except Exception:
        return []
    cols = max(1, sheet.get_width() // cw)
    out = []
    for i in range(cols):
        frame = pygame.Surface((cw, ch), pygame.SRCALPHA)
        frame.blit(sheet, (0, 0), pygame.Rect(i * cw, 0, cw, ch))
        out.append(frame)
    return out


def _scale_cropped(frame: pygame.Surface, y0: int, frame_h: int = SERGEY_FRAME_H) -> pygame.Surface:
    ch = 32 - y0
    cell = pygame.Surface((16, ch), pygame.SRCALPHA)
    cell.blit(frame, (0, -y0))
    sc = frame_h / float(ch)
    return pygame.transform.scale(cell, (max(8, int(round(16 * sc))), frame_h))


class WeakSergeySprites:
    """Слабая форма Сергея: idle / run / phone, как у димаса ботяры."""

    def __init__(self) -> None:
        wdir = asset("sergey", "weak")
        idle24 = _slice_strip(wdir / "Sergey_idle_anim_16x16.png")
        run24 = _slice_strip(wdir / "Sergey_run_16x16.png")
        phone = _slice_strip(wdir / "Sergey_phone_16x16.png")

        # Общий порог кропа, чтобы стопы не прыгали:
        min_top = 32
        for fr in (idle24 + run24):
            bb = fr.get_bounding_rect(min_alpha=15)
            if bb.height > 4:
                min_top = min(min_top, bb.top)
        crop_y0 = max(6, min(min_top, 14) - 1)

        self.idle: dict[str, pygame.Surface] = {}
        self.idle_anim: dict[str, list[pygame.Surface]] = {}
        self.run: dict[str, list[pygame.Surface]] = {}
        for d, (a, b) in _GROUPS.items():
            raw_idle = idle24[a:b]
            raw_run = run24[a:b]
            idle_frames = [_scale_cropped(fr, crop_y0) for fr in raw_idle]
            run_frames = [_scale_cropped(fr, crop_y0) for fr in raw_run]
            self.idle[d] = idle_frames[0] if idle_frames else self._fallback(d)
            self.idle_anim[d] = idle_frames or [self.idle[d]]
            self.run[d] = run_frames or [self.idle[d]]

        self.phone_portrait = _scale_cropped(phone[min(4, len(phone) - 1)], crop_y0) if phone else self.idle["down"]
        self.portrait = pygame.transform.scale(self.idle["down"], (self.idle["down"].get_width() * 2,
                                                                  self.idle["down"].get_height() * 2))

    @staticmethod
    def _fallback(direction: str) -> pygame.Surface:
        s = pygame.Surface((16, SERGEY_FRAME_H), pygame.SRCALPHA)
        pygame.draw.rect(s, (120, 90, 200), (4, 10, 8, 20), border_radius=3)
        return s

    def sprite(self, direction: str, moving: bool, t: float) -> pygame.Surface:
        d = direction if direction in _GROUPS else "down"
        if moving:
            grp = self.run.get(d) or [self.idle[d]]
            return grp[int(t * 13.0) % len(grp)]
        grp = self.idle_anim.get(d, [])
        if grp:
            return grp[int(t * 3.0) % len(grp)]
        return self.idle[d]


def strong_sergey_surface(app, stem: str = "areyouserious"):
    """СИЛЬНАЯ форма Сергея: обычный боевой стикер из `assets/sergey/` — точно
    тот же спрайт, что рисует настоящий бой (`app.assets.sergey[stem]`, ~152px).
    Это НЕ слабые пиксельки из `assets/sergey/weak/` (те — для Дня 1)."""
    sergey = getattr(getattr(app, "assets", None), "sergey", None) or {}
    im = sergey.get(stem) or sergey.get("areyouserious")
    if im is None and sergey:
        im = next(iter(sergey.values()))
    return im
