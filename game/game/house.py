# -*- coding: utf-8 -*-
"""Дом димаса ботяры под ареной.

Игра 2D top-down, поэтому дом — это одна большая крыша (видна у самой кромки арены)
плюс полоса стен с дверью ниже. Террасу и прочее не рисуем: сверху и так читается.

Мировые координаты: арена — круг радиуса ``ARENA_RADIUS`` в точке (0, 0), поэтому
дом стоит ниже её южной кромки. От арены видно только крышу — стены уходят вниз,
за пределы обзора камеры.
"""
from __future__ import annotations

import math

import pygame

from game.core.config import ARENA_RADIUS

HOUSE_W = 1040
HOUSE_H = 600
ROOF_H = 372
# Южная кромка арены (мир): y = +ARENA_RADIUS. Крыша начинается чуть ВЫШЕ кромки,
# чтобы её было видно из арены (в проёме между деревьями).
HOUSE_TOP = ARENA_RADIUS - 40
HOUSE_CX = 0.0

PATH_W = 168
PATH_TOP = ARENA_RADIUS - 70
PATH_BOTTOM = HOUSE_TOP + ROOF_H + 30

_HOUSE_CACHE: pygame.Surface | None = None
_HOUSE_ZOOM_CACHE: dict[float, pygame.Surface] = {}


def house_world_rect() -> pygame.Rect:
    """Прямоугольник дома в мировых координатах."""
    return pygame.Rect(int(HOUSE_CX - HOUSE_W // 2), int(HOUSE_TOP), HOUSE_W, HOUSE_H)


def build_house_surface() -> pygame.Surface:
    """Статичная картинка дома (крыша + стены + дверь + труба)."""
    s = pygame.Surface((HOUSE_W, HOUSE_H), pygame.SRCALPHA)
    ridge_y = ROOF_H // 2

    # --- Крыша: два ската, разные оттенки, чтобы читался изморозенный top-down ---
    pygame.draw.polygon(s, (158, 66, 60), [(0, 0), (HOUSE_W, 0), (HOUSE_W - 64, ridge_y), (64, ridge_y)])
    pygame.draw.polygon(s, (120, 46, 44), [(64, ridge_y), (HOUSE_W - 64, ridge_y), (HOUSE_W, ROOF_H), (0, ROOF_H)])

    # Ровная черепица: горизонтальные полосы на обоих скатах.
    for y in range(14, ROOF_H, 22):
        if y < ridge_y:
            t = y / float(ridge_y)
            x0 = int(64 * t)
            x1 = HOUSE_W - x0
            pygame.draw.line(s, (176, 84, 76, 120), (x0, y), (x1, y), 2)
        else:
            t = (y - ridge_y) / float(ROOF_H - ridge_y)
            x0 = int(64 * (1.0 - t))
            x1 = HOUSE_W - x0
            pygame.draw.line(s, (96, 34, 34, 130), (x0, y), (x1, y), 2)

    # Конёк.
    pygame.draw.line(s, (206, 120, 96), (64, ridge_y), (HOUSE_W - 64, ridge_y), 5)
    pygame.draw.line(s, (86, 30, 30), (64, ridge_y + 4), (HOUSE_W - 64, ridge_y + 4), 2)

    # Контур крыши.
    pygame.draw.polygon(s, (74, 26, 26), [(0, 0), (HOUSE_W, 0), (HOUSE_W - 64, ridge_y),
                                          (HOUSE_W, ROOF_H), (0, ROOF_H), (64, ridge_y)], 5)

    # Труба с лёгкой шляпкой.
    ch = pygame.Rect(HOUSE_W - 250, ridge_y - 74, 84, 118)
    pygame.draw.rect(s, (96, 96, 104), ch, border_radius=6)
    pygame.draw.rect(s, (64, 64, 72), ch, 4, border_radius=6)
    pygame.draw.rect(s, (120, 120, 130), (ch.x - 8, ch.y - 12, ch.w + 16, 22), border_radius=5)

    # --- Стены ниже крыши: полоса с дверью и двумя окнами ---
    wall = pygame.Rect(0, ROOF_H, HOUSE_W, HOUSE_H - ROOF_H)
    pygame.draw.rect(s, (196, 172, 132), wall)
    pygame.draw.rect(s, (150, 126, 96), wall, 5)
    # Доски стены.
    for y in range(ROOF_H + 18, HOUSE_H, 26):
        pygame.draw.line(s, (176, 152, 116, 150), (6, y), (HOUSE_W - 6, y), 2)

    # Дверь по центру.
    door = pygame.Rect(HOUSE_W // 2 - 74, ROOF_H + 34, 148, HOUSE_H - ROOF_H - 44)
    pygame.draw.rect(s, (108, 68, 42), door, border_radius=8)
    pygame.draw.rect(s, (72, 44, 26), door, 4, border_radius=8)
    pygame.draw.rect(s, (86, 52, 32), (door.x + 12, door.y + 14, door.w - 24, door.h - 26), border_radius=6)
    pygame.draw.circle(s, (232, 200, 96), (door.right - 26, door.centery), 6)

    # Два окна.
    for wx in (HOUSE_W // 4 - 62, HOUSE_W * 3 // 4 - 62):
        win = pygame.Rect(wx, ROOF_H + 58, 124, 104)
        pygame.draw.rect(s, (74, 96, 120), win, border_radius=6)
        pygame.draw.rect(s, (58, 44, 34), win, 5, border_radius=6)
        pygame.draw.line(s, (58, 44, 34), (win.centerx, win.y + 4), (win.centerx, win.bottom - 4), 4)
        pygame.draw.line(s, (58, 44, 34), (win.x + 4, win.centery), (win.right - 4, win.centery), 4)

    # Крыльцо перед дверью.
    porch = pygame.Rect(door.centerx - 108, HOUSE_H - 26, 216, 30)
    pygame.draw.rect(s, (168, 150, 122), porch, border_radius=6)
    pygame.draw.rect(s, (128, 110, 88), porch, 3, border_radius=6)
    return s


def _house_surface(zoom: float) -> pygame.Surface:
    global _HOUSE_CACHE
    if _HOUSE_CACHE is None:
        _HOUSE_CACHE = build_house_surface()
    z = round(float(zoom), 3)
    cached = _HOUSE_ZOOM_CACHE.get(z)
    if cached is None:
        w = max(1, int(round(HOUSE_W * z)))
        h = max(1, int(round(HOUSE_H * z)))
        cached = pygame.transform.smoothscale(_HOUSE_CACHE, (w, h))
        if len(_HOUSE_ZOOM_CACHE) > 6:
            _HOUSE_ZOOM_CACHE.clear()
        _HOUSE_ZOOM_CACHE[z] = cached
    return cached


def _path_surface(zoom: float) -> pygame.Surface:
    """Дорожка от кромки арены к крыльцу (асфальт/утоптанная земля)."""
    key = ("path", round(float(zoom), 3))
    cached = _HOUSE_ZOOM_CACHE.get(key)
    if cached is not None:
        return cached
    w = max(1, int(round(PATH_W * zoom)))
    h = max(1, int(round((PATH_BOTTOM - PATH_TOP) * zoom)))
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((150, 128, 96, 235))
    # Неровные края и камешки, чтобы не выглядела идеальной полосой.
    rr = 0.0
    while rr < h:
        jitter = int(round(math.sin(rr * 0.09) * 5 * zoom))
        surf.fill((126, 106, 78, 235), (0, int(rr), max(1, int(8 * zoom) + jitter), max(1, int(3 * zoom))))
        surf.fill((126, 106, 78, 235), (w - max(1, int(8 * zoom)) - jitter, int(rr),
                                        max(1, int(8 * zoom)) + jitter, max(1, int(3 * zoom))))
        rr += 26 * zoom
    _HOUSE_ZOOM_CACHE[key] = surf
    if len(_HOUSE_ZOOM_CACHE) > 8:
        for k in list(_HOUSE_ZOOM_CACHE.keys())[:-6]:
            _HOUSE_ZOOM_CACHE.pop(k, None)
    return surf


def draw_house(surf: pygame.Surface, camera, *, smoke_t: float = 0.0) -> None:
    """Рисует дом и дорожку к нему в мировых координатах (под ареной)."""
    sw, sh = surf.get_size()
    zoom = float(getattr(camera, "zoom", 1.0)) or 1.0

    # Дорожка: от южной кромки арены к крыльцу.
    px, py = camera.world_to_screen_xy(HOUSE_CX - PATH_W // 2, PATH_TOP)
    path = _path_surface(zoom)
    if px + path.get_width() > 0 and px < sw and py + path.get_height() > 0 and py < sh:
        surf.blit(path, (px, py))

    # Дом.
    house = _house_surface(zoom)
    hx, hy = camera.world_to_screen_xy(HOUSE_CX - HOUSE_W // 2, HOUSE_TOP)
    if hx + house.get_width() > 0 and hx < sw and hy + house.get_height() > 0 and hy < sh:
        surf.blit(house, (hx, hy))

    # Дымок из трубы — лёгкое движение, чтобы дом не выглядел мёртвым.
    if smoke_t:
        cx, cy = camera.world_to_screen_xy(HOUSE_CX + HOUSE_W // 2 - 250 + 42, HOUSE_TOP + ROOF_H // 2 - 92)
        for i in range(3):
            ph = (smoke_t * 0.6 + i * 0.33) % 1.0
            r = int((10 + 26 * ph) * zoom)
            a = int(70 * (1.0 - ph))
            if r > 1 and a > 0:
                smoke = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(smoke, (226, 226, 232, a), (r, r), r)
                surf.blit(smoke, (cx - r + int(math.sin(ph * 5.0 + i) * 12 * zoom), cy - r - int(ph * 90 * zoom)))
