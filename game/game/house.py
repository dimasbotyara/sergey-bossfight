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


# ===========================================================================
#  Участок дачи: железный забор, подвал, грядки, сарай, тазик с водой
# ===========================================================================
# Всё это видно в основном геймплее (и в сюжетке), кроме грядок: они лежат
# справа от арены, за пределами обзора камеры в бою.

FENCE_Y_TOP = ARENA_RADIUS + 60          # верхний край забора (под ареной)
FENCE_X = 2100                            # боковые стойки забора
FENCE_Y_BOTTOM = HOUSE_TOP + HOUSE_H + 300
FENCE_H = 96

BASEMENT_W = 320
BASEMENT_H = 210
BASEMENT_X = int(HOUSE_CX + HOUSE_W // 2 + 150)   # справа от дома
BASEMENT_Y = int(HOUSE_TOP + ROOF_H + 90)

SHED_W = 460
SHED_H = 420
SHED_ROOF_H = 250
SHED_X = int(HOUSE_CX - HOUSE_W // 2 - SHED_W - 180)   # слева от дома
SHED_Y = int(HOUSE_TOP + 60)

# Тазик с водой — рядом с сараем.
BASIN_W = 190
BASIN_H = 120
BASIN_X = SHED_X + SHED_W - 30
BASIN_Y = int(SHED_Y + SHED_H - 20)

# Грядки — справа от арены (в бою не видны: камера не докатывается так далеко).
BEDS_ORIGIN = pygame.Vector2(ARENA_RADIUS + 100, 150.0)
BED_W = 150
BED_H = 110
BED_GAP = 40
BEDS_COUNT = 4

_FENCE_CACHE: dict[int, pygame.Surface] = {}


def fence_rect() -> pygame.Rect:
    return pygame.Rect(-FENCE_X, FENCE_Y_TOP, FENCE_X * 2, FENCE_Y_BOTTOM - FENCE_Y_TOP)


def basement_rect() -> pygame.Rect:
    return pygame.Rect(BASEMENT_X, BASEMENT_Y, BASEMENT_W, BASEMENT_H)


def shed_rect() -> pygame.Rect:
    return pygame.Rect(SHED_X, SHED_Y, SHED_W, SHED_H)


def basin_rect() -> pygame.Rect:
    return pygame.Rect(BASIN_X, BASIN_Y, BASIN_W, BASIN_H)


def bed_rects() -> list[pygame.Rect]:
    """Четыре грядки справа от арены (одна и та же раскладка всегда — без рандома)."""
    out = []
    for i in range(BEDS_COUNT):
        col = i % 2
        row = i // 2
        x = int(BEDS_ORIGIN.x + col * (BED_W + BED_GAP))
        y = int(BEDS_ORIGIN.y + row * (BED_H + BED_GAP))
        out.append(pygame.Rect(x, y, BED_W, BED_H))
    return out


def _fence_tile() -> pygame.Surface:
    """Один пролёт железного забора: две стойки + решётка (64×96)."""
    key = 64
    cached = _FENCE_CACHE.get(key)
    if cached is not None:
        return cached
    s = pygame.Surface((64, FENCE_H), pygame.SRCALPHA)
    iron = (150, 158, 168)
    dark = (96, 104, 116)
    # Решётка
    for x in (10, 22, 34, 46, 58):
        pygame.draw.line(s, dark, (x, 12), (x, FENCE_H - 6), 2)
        pygame.draw.line(s, iron, (x + 1, 12), (x + 1, FENCE_H - 6), 1)
    # Горизонтали
    pygame.draw.line(s, iron, (0, 20), (64, 20), 3)
    pygame.draw.line(s, iron, (0, FENCE_H - 20), (64, FENCE_H - 20), 3)
    # Стойка с навершием
    pygame.draw.rect(s, dark, (0, 4, 9, FENCE_H - 8), border_radius=3)
    pygame.draw.polygon(s, iron, [(0, 4), (9, 4), (4.5, -6)])
    pygame.draw.rect(s, iron, (1, 8, 7, FENCE_H - 14), border_radius=2)
    _FENCE_CACHE[key] = s
    return s


def draw_fence(surf: pygame.Surface, camera, rect: pygame.Rect | None = None) -> None:
    """Железный забор по периметру участка.

    По умолчанию — нижняя часть участка под ареной; можно передать свой
    прямоугольник (арена и дом при этом остаются ВНУТРИ участка)."""
    tile = _fence_tile()
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    sw, sh = surf.get_size()

    def _row(y_world: float, x0: float, x1: float, step: int = 64) -> None:
        x = x0
        while x < x1:
            sx, sy = camera.world_to_screen_xy(x, y_world)
            tw, th = int(round(tile.get_width() * z)), int(round(tile.get_height() * z))
            if sx + tw > 0 and sx < sw and sy + th > 0 and sy < sh:
                surf.blit(pygame.transform.smoothscale(tile, (tw, th)), (sx, sy))
            x += step

    if rect is None:
        _row(FENCE_Y_TOP, -FENCE_X, FENCE_X)
        _row(FENCE_Y_BOTTOM - FENCE_H, -FENCE_X, FENCE_X)
        return
    x0, x1 = float(rect.left), float(rect.right)
    y0, y1 = float(rect.top), float(rect.bottom)
    _row(y0, x0, x1)
    _row(y1 - FENCE_H, x0, x1)
    # Боковые стороны — тот же тайл, повёрнутый на 90°
    side = pygame.transform.rotate(tile, 90)
    step = 64
    y = y0
    while y < y1:
        for xx in (x0, x1 - FENCE_H):
            sx, sy = camera.world_to_screen_xy(xx, y)
            tw, th = int(round(side.get_width() * z)), int(round(side.get_height() * z))
            if sx + tw > 0 and sx < sw and sy + th > 0 and sy < sh:
                surf.blit(pygame.transform.smoothscale(side, (tw, th)), (sx, sy))
        y += step


def draw_basement(surf: pygame.Surface, camera, *, locked: bool = True) -> None:
    """Подвал справа от дома: крыльцо с решёткой (пока закрыт)."""
    x, y = camera.world_to_screen_xy(BASEMENT_X, BASEMENT_Y)
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    w, h = int(BASEMENT_W * z), int(BASEMENT_H * z)
    r = pygame.Rect(x, y, w, h)
    if not r.colliderect(surf.get_rect()):
        return
    # Ступеньки вниз
    pygame.draw.rect(surf, (128, 118, 108), r.inflate(18, 18), border_radius=10)
    pygame.draw.rect(surf, (78, 70, 64), r, border_radius=8)
    for i in range(4):
        sy = r.y + int(r.h * (0.22 + i * 0.19))
        pygame.draw.rect(surf, (150, 140, 128), (r.x + 8, sy, r.w - 16, max(3, int(r.h * 0.07))))
    # Решётка/дверь
    door = pygame.Rect(r.centerx - int(r.w * 0.26), r.y + int(r.h * 0.14), int(r.w * 0.52), int(r.h * 0.7))
    pygame.draw.rect(surf, (60, 62, 68), door, border_radius=6)
    for i in range(6):
        dx = door.x + int(door.w * (i + 0.5) / 6)
        pygame.draw.line(surf, (140, 146, 156), (dx, door.y + 4), (dx, door.bottom - 4), max(1, int(2 * z)))
    if locked:
        # Замок
        lock = pygame.Rect(door.centerx - int(14 * z), door.centery - int(16 * z), int(28 * z), int(30 * z))
        pygame.draw.rect(surf, (226, 186, 70), lock, border_radius=5)
        pygame.draw.arc(surf, (226, 186, 70), (lock.x + int(6 * z), lock.y - int(10 * z), int(16 * z), int(20 * z)), 0, math.pi, max(2, int(3 * z)))


def draw_shed(surf: pygame.Surface, camera, *, smoke_t: float = 0.0) -> None:
    """Сарай слева от дома: крыша сверху, дверной проём снизу (внутрь не видно)."""
    x, y = camera.world_to_screen_xy(SHED_X, SHED_Y)
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    w, h = int(SHED_W * z), int(SHED_H * z)
    roof_h = int(SHED_ROOF_H * z)
    r = pygame.Rect(x, y, w, h)
    if not r.colliderect(surf.get_rect()):
        return
    # Крыша (двускатная, вид сверху)
    pygame.draw.polygon(surf, (122, 84, 62), [(r.x, r.y), (r.right, r.y), (r.centerx, r.y + roof_h)])
    pygame.draw.polygon(surf, (96, 62, 44), [(r.x, r.y), (r.centerx, r.y + roof_h), (r.x, r.y + roof_h + int(h * 0.28))])
    pygame.draw.polygon(surf, (140, 98, 72), [(r.right, r.y), (r.centerx, r.y + roof_h), (r.right, r.y + roof_h + int(h * 0.28))])
    # Доски крыши
    for i in range(1, 7):
        t = i / 7.0
        yy = r.y + int(roof_h * t)
        half = int((w / 2.0) * t)
        pygame.draw.line(surf, (78, 48, 34), (r.centerx - half, yy), (r.centerx + half, yy), max(1, int(2 * z)))
    pygame.draw.polygon(surf, (64, 38, 26), [(r.x, r.y), (r.right, r.y), (r.centerx, r.y + roof_h),
                                             (r.right, r.y + roof_h + int(h * 0.28)), (r.x, r.y + roof_h + int(h * 0.28))],
                        max(2, int(4 * z)))
    # Стены
    wall = pygame.Rect(r.x, r.y + roof_h, w, h - roof_h)
    pygame.draw.rect(surf, (176, 150, 112), wall)
    pygame.draw.rect(surf, (128, 104, 76), wall, max(2, int(4 * z)))
    for i in range(6):
        yy = wall.y + int(wall.h * (i + 1) / 7)
        pygame.draw.line(surf, (152, 128, 94), (wall.x + 6, yy), (wall.right - 6, yy), max(1, int(2 * z)))
    # Дверной проём (тёмный — внутрь не видно)
    door = pygame.Rect(wall.centerx - int(wall.w * 0.2), wall.y + int(wall.h * 0.18), int(wall.w * 0.4), int(wall.h * 0.72))
    pygame.draw.rect(surf, (30, 22, 18), door, border_radius=max(3, int(6 * z)))
    pygame.draw.rect(surf, (96, 70, 48), door, max(2, int(3 * z)), border_radius=max(3, int(6 * z)))
    # Ручка
    pygame.draw.circle(surf, (214, 190, 120), (door.right - int(12 * z), door.centery), max(2, int(4 * z)))


def draw_basin(surf: pygame.Surface, camera, *, t: float = 0.0) -> None:
    """Деревянный тазик с водой рядом с сараем."""
    x, y = camera.world_to_screen_xy(BASIN_X, BASIN_Y)
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    w, h = int(BASIN_W * z), int(BASIN_H * z)
    r = pygame.Rect(x, y, w, h)
    if not r.colliderect(surf.get_rect()):
        return
    # Деревянные бока
    pygame.draw.rect(surf, (150, 110, 70), r, border_radius=max(4, int(10 * z)))
    pygame.draw.rect(surf, (104, 74, 46), r, max(2, int(3 * z)), border_radius=max(4, int(10 * z)))
    # Вода
    water = r.inflate(-int(14 * z), -int(18 * z))
    water.y += int(8 * z)
    pygame.draw.ellipse(surf, (86, 168, 214), water)
    pygame.draw.ellipse(surf, (140, 214, 246), water, max(1, int(2 * z)))
    # Блики на воде
    for i in range(3):
        ph = (t * 0.7 + i * 0.33) % 1.0
        bx = water.x + int(water.w * (0.2 + 0.6 * ph))
        by = water.centery + int(math.sin(ph * 6.28 + i) * water.h * 0.18)
        pygame.draw.ellipse(surf, (206, 240, 255), (bx, by, max(2, int(16 * z)), max(1, int(4 * z))))


def draw_beds(surf: pygame.Surface, camera, *, t: float = 0.0, dug: set[int] | None = None,
              highlight: set[int] | None = None) -> None:
    """Грядки справа от арены. dug — какие уже вскопаны, highlight — какие надо сделать."""
    dug = dug or set()
    highlight = highlight or set()
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    for i, bed in enumerate(bed_rects()):
        x, y = camera.world_to_screen_xy(bed.x, bed.y)
        w, h = int(bed.w * z), int(bed.h * z)
        r = pygame.Rect(x, y, w, h)
        if not r.colliderect(surf.get_rect()):
            continue
        # Земля
        base = (96, 66, 44) if i in dug else (128, 92, 62)
        pygame.draw.rect(surf, base, r, border_radius=max(3, int(8 * z)))
        pygame.draw.rect(surf, (72, 48, 32), r, max(2, int(3 * z)), border_radius=max(3, int(8 * z)))
        # Бордюр
        pygame.draw.rect(surf, (160, 122, 82), r.inflate(int(6 * z), int(6 * z)), max(2, int(3 * z)),
                         border_radius=max(4, int(10 * z)))
        if i in dug:
            # Вспаханные борозды
            for k in range(4):
                by = r.y + int(r.h * (k + 0.5) / 4)
                pygame.draw.line(surf, (74, 50, 34), (r.x + int(10 * z), by), (r.right - int(10 * z), by), max(1, int(3 * z)))
        if i in highlight:
            pulse = 0.55 + 0.45 * math.sin(t * 5.0)
            col = (255, 232, 96)
            pygame.draw.rect(surf, col, r.inflate(int(10 * z), int(10 * z)), max(2, int(4 * z)),
                             border_radius=max(5, int(12 * z)))
            # Жёлтая заливка-подсветка
            glow = pygame.Surface((r.w + 20, r.h + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 232, 96, int(70 * pulse)), glow.get_rect(), border_radius=12)
            surf.blit(glow, (r.x - 10, r.y - 10))
