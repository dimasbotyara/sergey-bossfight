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

from game.core.config import ARENA_RADIUS, asset
from game.core.utils import get_smooth_scaled

# Дом и сарай подобраны под рост игрока «димас ботяра» (~56 мировых пикселей,
# спрайт 16×32 в ×3.5): дверь чуть выше и шире него, чтобы было видно, что в неё
# можно войти. Соотношения примерно реальные (дом ≈ 3 роста человека в высоту).
HOUSE_W = 250
HOUSE_H = 185
ROOF_H = 95
# Южная кромка арены (мир): y = +ARENA_RADIUS. Между ареной и домом — заметный
# кусок участка с дорожкой (раньше дом стоял вплотную к кругу и крыша даже
# наезжала на его кромку).
HOUSE_GAP = 260
HOUSE_TOP = ARENA_RADIUS + HOUSE_GAP
HOUSE_CX = 0.0

PATH_W = 110
PATH_TOP = ARENA_RADIUS - 70
PATH_BOTTOM = HOUSE_TOP + ROOF_H + 16

# Дымоход (общая точка для отрисовки дома и дымка):
CHIMNEY_DX = int(HOUSE_W * 0.68)
CHIMNEY_W = 34

_HOUSE_CACHE: pygame.Surface | None = None
_HOUSE_ZOOM_CACHE: dict[float, pygame.Surface] = {}


def house_world_rect() -> pygame.Rect:
    """Прямоугольник дома в мировых координатах."""
    return pygame.Rect(int(HOUSE_CX - HOUSE_W // 2), int(HOUSE_TOP), HOUSE_W, HOUSE_H)


def build_house_surface() -> pygame.Surface:
    """Статичная картинка дома (крыша + стены + дверь + труба) под рост игрока."""
    s = pygame.Surface((HOUSE_W, HOUSE_H), pygame.SRCALPHA)
    ridge_y = ROOF_H // 2

    # --- Крыша (top-down): два ровных прямоугольных ската, читаются как крыша ---
    # Верхний скат светлее (смотрит на юг), нижний темнее — читается объём.
    pygame.draw.rect(s, (196, 92, 84), (0, 0, HOUSE_W, ridge_y))
    pygame.draw.rect(s, (150, 58, 54), (0, ridge_y, HOUSE_W, ROOF_H - ridge_y))

    # Черепица: горизонтальные ряды, но в шахматном порядке для читаемости.
    row_h = 14
    for r_i, y in enumerate(range(8, ROOF_H - 4, row_h)):
        if y < ridge_y:
            # Альфу НЕ задаём: линии на SRCALPHA-поверхности заменяют пиксели, и полупрозрачные
            # швы крыши пропускали траву насквозь («полупрозрачный дом») — здесь цвета уже смешаны вручную.
            line_col, dash_col = (207, 102, 93), (184, 83, 75)
        else:
            line_col, dash_col = (133, 48, 46), (115, 41, 38)
        pygame.draw.line(s, line_col, (4, y), (HOUSE_W - 4, y), 2)
        offset = (r_i % 2) * 18
        for x in range(8 + offset, HOUSE_W - 8, 36):
            pygame.draw.line(s, dash_col, (x, y + 1), (x, min(y + row_h - 2, ROOF_H - 2)), 2)

    # Конёк — широкая светлая полоса с тёмным кантом.
    pygame.draw.rect(s, (222, 132, 106), (0, ridge_y - 3, HOUSE_W, 7))
    pygame.draw.line(s, (110, 34, 32), (0, ridge_y + 5), (HOUSE_W, ridge_y + 5), 2)

    # Карниз (низ крыши) — тёмная полоса + светлая кромка.
    pygame.draw.line(s, (88, 30, 30), (0, ROOF_H - 5), (HOUSE_W, ROOF_H - 5), 5)
    pygame.draw.line(s, (190, 91, 83), (0, ROOF_H - 8), (HOUSE_W, ROOF_H - 8), 1)

    # Контур крыши — простой прямоугольник:
    pygame.draw.rect(s, (74, 26, 26), (0, 0, HOUSE_W, ROOF_H), 3, border_radius=2)

    # Труба с лёгкой шляпкой.
    ch = pygame.Rect(CHIMNEY_DX, ridge_y - 26, CHIMNEY_W, 46)
    pygame.draw.rect(s, (96, 96, 104), ch, border_radius=3)
    pygame.draw.rect(s, (64, 64, 72), ch, 2, border_radius=3)
    pygame.draw.rect(s, (120, 120, 130), (ch.x - 5, ch.y - 7, ch.w + 10, 11), border_radius=2)

    # --- Стены ниже крыши: полоса с дверью и двумя окнами ---
    wall = pygame.Rect(0, ROOF_H, HOUSE_W, HOUSE_H - ROOF_H)
    pygame.draw.rect(s, (196, 172, 132), wall)
    pygame.draw.rect(s, (150, 126, 96), wall, 3)
    # Горизонтальные швы досок.
    for y in range(ROOF_H + 12, HOUSE_H, 15):
        pygame.draw.line(s, (184, 160, 123), (4, y), (HOUSE_W - 4, y), 1)

    # Дверь по центру — чуть выше и шире игрока (56px спрайт): в неё реально «пролезешь».
    door_w, door_h = 46, 66
    door = pygame.Rect(HOUSE_W // 2 - door_w // 2, HOUSE_H - 5 - door_h, door_w, door_h)
    pygame.draw.rect(s, (108, 68, 42), door, border_radius=4)
    pygame.draw.rect(s, (72, 44, 26), door, 2, border_radius=4)
    pygame.draw.rect(s, (86, 52, 32), (door.x + 6, door.y + 8, door.w - 12, door.h - 13), border_radius=3)
    # Вертикальная филёнка двери + ручка.
    pygame.draw.line(s, (72, 44, 26), (door.centerx, door.y + 9), (door.centerx, door.bottom - 6), 2)
    pygame.draw.circle(s, (232, 200, 96), (door.right - 9, door.centery), 2)

    # Два окна.
    for wx in (HOUSE_W // 4 - 20, HOUSE_W * 3 // 4 - 20):
        win = pygame.Rect(wx, ROOF_H + 24, 40, 28)
        pygame.draw.rect(s, (74, 96, 120), win, border_radius=3)
        pygame.draw.rect(s, (58, 44, 34), win, 3, border_radius=3)
        pygame.draw.line(s, (58, 44, 34), (win.centerx, win.y + 2), (win.centerx, win.bottom - 2), 2)
        pygame.draw.line(s, (58, 44, 34), (win.x + 2, win.centery), (win.right - 2, win.centery), 2)

    # Крыльцо перед дверью.
    porch = pygame.Rect(door.centerx - 40, HOUSE_H - 8, 80, 9)
    pygame.draw.rect(s, (168, 150, 122), porch, border_radius=3)
    pygame.draw.rect(s, (128, 110, 88), porch, 2, border_radius=3)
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


def _path_mask(w: int, h: int, fade_top: float, taper: float, start: float = 0.0) -> pygame.Surface:
    """Маска дорожки: плавное растворение верхнего края + сужение к арене (перспектива).

    Нужна там, где дорожка входит в кадр не от кромки арены, а «из ниоткуда» (экран
    выбора дня: камера поднята к дому) — иначе верхний срез читался обрезанной доской.
    `start` — ряд поверхности, с которого начинается видимая часть кадра (всё выше кадра
    прозрачно, а фейд и сужение считаются от него, иначе они остаются за верхним краем).
    """
    mask = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
    st = max(0, min(int(h) - 1, int(round(float(start)))))
    fade_px = max(1.0, float(fade_top))
    tw = float(max(0.0, min(0.75, taper)))
    span = max(1.0, float(h - 1 - st))
    for y in range(st, h):
        t = (y - st) / span
        inset = int(round(w * 0.5 * tw * (1.0 - t)))
        x0, x1 = inset, w - 1 - inset
        if x1 <= x0:
            continue
        a = 255
        if y - st < fade_px:
            a = int(round(255 * (max(0.5, y - st + 0.5) / fade_px) ** 1.4))
        if a <= 0:
            continue
        pygame.draw.line(mask, (255, 255, 255, a), (x0, y), (x1, y))
    return mask


def _path_surface(zoom: float, fade_top: float = 0.0, taper: float = 0.0,
                  start: float = 0.0) -> pygame.Surface:
    """Дорожка от кромки арены к крыльцу (асфальт/утоптанная земля).

    `fade_top` — сколько пикселей поверхности сверху растворяются в траве (0 — резкая кромка),
    `taper` — насколько сузить верхний край (0 — ровная полоса, 0.5 — вдвое уже),
    `start` — с какого ряда поверхности начинается видимая область кадра (см. `_path_mask`).
    """
    key = ("path", round(float(zoom), 3), round(float(fade_top), 1),
           round(float(taper), 3), int(round(float(start))))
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
    if fade_top > 0.0 or taper > 0.0:
        surf.blit(_path_mask(w, h, fade_top, taper, start), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    _HOUSE_ZOOM_CACHE[key] = surf
    if len(_HOUSE_ZOOM_CACHE) > 8:
        for k in list(_HOUSE_ZOOM_CACHE.keys())[:-6]:
            _HOUSE_ZOOM_CACHE.pop(k, None)
    return surf


def draw_path(surf: pygame.Surface, camera, *, fade_top: float = 0.0, taper: float = 0.0) -> None:
    """Дорожка от кромки арены к крыльцу (отдельный проход — рисуется ПОД персонажами).

    `fade_top` (мировые пиксели) и `taper` нужны для «открыточных» кадров, где дорожка
    входит в обзор не от кромки арены: там резкий верхний срез выглядел обрезанной доской.
    Оба параметра считаются от верхнего края кадра, а не от начала дорожки — иначе они
    оставались бы за кадром (камера поднята к дому, начало дорожки выше экрана).
    """
    sw, sh = surf.get_size()
    zoom = float(getattr(camera, "zoom", 1.0)) or 1.0
    px, py = camera.world_to_screen_xy(HOUSE_CX - PATH_W // 2, PATH_TOP)
    start = 0.0
    if fade_top > 0.0 or taper > 0.0:
        start = max(0.0, -float(py))            # ряд поверхности, который приходится на y=0 кадра
    path = _path_surface(zoom, float(fade_top) * zoom, taper, start)
    if px + path.get_width() > 0 and px < sw and py + path.get_height() > 0 and py < sh:
        surf.blit(path, (px, py))


def draw_house(surf: pygame.Surface, camera, *, smoke_t: float = 0.0, with_path: bool = True) -> None:
    """Рисует дом (и, если `with_path`, дорожку) в мировых координатах (под ареной).

    `with_path=False` — только дом: дорожка выводится отдельно через `draw_path`
    в фоновом проходе, чтобы не закрашивать полупрозрачной заливкой тех, кто стоит на ней."""
    sw, sh = surf.get_size()
    zoom = float(getattr(camera, "zoom", 1.0)) or 1.0

    if with_path:
        draw_path(surf, camera)

    # Дом.
    house = _house_surface(zoom)
    hx, hy = camera.world_to_screen_xy(HOUSE_CX - HOUSE_W // 2, HOUSE_TOP)
    if hx + house.get_width() > 0 and hx < sw and hy + house.get_height() > 0 and hy < sh:
        surf.blit(house, (hx, hy))

    # Дымок из трубы — лёгкое движение, чтобы дом не выглядел мёртвым.
    if smoke_t:
        cx, cy = camera.world_to_screen_xy(HOUSE_CX + CHIMNEY_DX + CHIMNEY_W // 2, HOUSE_TOP + ROOF_H // 2 - 32)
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
FENCE_H = 44

BASEMENT_W = 112
BASEMENT_H = 80
BASEMENT_X = int(HOUSE_CX + HOUSE_W // 2 + 64)   # справа от дома
BASEMENT_Y = int(HOUSE_TOP + ROOF_H + 26)

# Сарай под рост игрока: дверь 44×56 при спрайте 56px.
SHED_W = 150
SHED_H = 128
SHED_ROOF_H = 56
SHED_X = int(HOUSE_CX - HOUSE_W // 2 - SHED_W - 260)   # слева от дома — заметное расстояние
SHED_Y = int(HOUSE_TOP + 34)

# Тазик с водой — слева от сарая (Kenney Tiny Farm: 0110+0111, деревянный, с водой).
BASIN_W = 96
BASIN_H = 48
BASIN_X = int(SHED_X - BASIN_W - 14)
BASIN_Y = int(SHED_Y + SHED_H - BASIN_H)

# Грядки — справа от арены (в бою не видны: камера не докатывается так далеко).
BEDS_ORIGIN = pygame.Vector2(ARENA_RADIUS + 170, 150.0)
BED_W = 92
BED_H = 66
BED_GAP = 44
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
        pygame.draw.line(s, dark, (x, 6), (x, FENCE_H - 3), 2)
        pygame.draw.line(s, iron, (x + 1, 6), (x + 1, FENCE_H - 3), 1)
    # Горизонтали
    pygame.draw.line(s, iron, (0, 10), (64, 10), 2)
    pygame.draw.line(s, iron, (0, FENCE_H - 12), (64, FENCE_H - 12), 2)
    # Стойка с навершием
    pygame.draw.rect(s, dark, (0, 4, 9, FENCE_H - 8), border_radius=3)
    pygame.draw.polygon(s, iron, [(0, 4), (9, 4), (4.5, -6)])
    pygame.draw.rect(s, iron, (1, 8, 7, FENCE_H - 14), border_radius=2)
    _FENCE_CACHE[key] = s
    return s


_FENCE_SIDE_CACHE: pygame.Surface | None = None


def _fence_side_tile() -> pygame.Surface:
    """Повёрнутый тайл забора кэшируется отдельно от обычного."""
    global _FENCE_SIDE_CACHE
    if _FENCE_SIDE_CACHE is None:
        _FENCE_SIDE_CACHE = pygame.transform.rotate(_fence_tile(), 90)
    return _FENCE_SIDE_CACHE


def draw_fence(surf: pygame.Surface, camera, rect: pygame.Rect | None = None, *,
               edges: str = "all") -> None:
    """Железный забор по периметру участка.

    По умолчанию — нижняя часть участка под ареной; можно передать свой
    прямоугольник (арена и дом при этом остаются ВНУТРИ участка).

    `edges`: ``all`` — весь забор; ``back`` — только дальняя (верхняя) сторона
    (рисуется ПОСЛЕ актёров, чтобы игрок проходил за ней); ``front`` —
    ближняя сторона и бока (рисуется ДО актёров)."""
    tile = _fence_tile()
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    sw, sh = surf.get_size()

    def _row(y_world: float, x0: float, x1: float, step: int = 64) -> None:
        x = x0
        while x < x1:
            sx, sy = camera.world_to_screen_xy(x, y_world)
            tw, th = int(round(tile.get_width() * z)), int(round(tile.get_height() * z))
            if sx + tw > 0 and sx < sw and sy + th > 0 and sy < sh:
                surf.blit(get_smooth_scaled(tile, (tw, th)), (sx, sy))
            x += step

    def _sides(y0: float, y1: float, x0: float, x1: float, step: int = 64) -> None:
        side = _fence_side_tile()
        y = y0
        while y < y1:
            for xx in (x0, x1 - FENCE_H):
                sx, sy = camera.world_to_screen_xy(xx, y)
                tw, th = int(round(side.get_width() * z)), int(round(side.get_height() * z))
                if sx + tw > 0 and sx < sw and sy + th > 0 and sy < sh:
                    surf.blit(get_smooth_scaled(side, (tw, th)), (sx, sy))
            y += step

    if rect is None:
        _row(FENCE_Y_TOP, -FENCE_X, FENCE_X)
        _row(FENCE_Y_BOTTOM - FENCE_H, -FENCE_X, FENCE_X)
        return
    x0, x1 = float(rect.left), float(rect.right)
    y0, y1 = float(rect.top), float(rect.bottom)
    if edges in ("all", "back"):
        _row(y0, x0, x1)
    if edges in ("all", "front"):
        _row(y1 - FENCE_H, x0, x1)
        # Боковые стороны — тот же тайл, повёрнутый на 90°
        _sides(y0, y1, x0, x1)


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
    # Крыша (top-down, как у дома): два ровных ската, конёк, черепица.
    roof = pygame.Rect(r.x, r.y, w, roof_h + int(h * 0.28))
    ridge_y = roof.y + roof.h // 2
    pygame.draw.rect(surf, (158, 116, 78), (roof.x, roof.y, roof.w, ridge_y - roof.y))
    pygame.draw.rect(surf, (112, 76, 48), (roof.x, ridge_y, roof.w, roof.bottom - ridge_y))
    # Черепица: горизонтальные ряды со сдвигом
    row_h = max(6, int(12 * z))
    for r_i, yy in enumerate(range(roof.y + 5, roof.bottom - 2, row_h)):
        if yy < ridge_y:
            line_col, dash_col = (180, 140, 96), (140, 100, 64)
        else:
            line_col, dash_col = (128, 88, 54), (84, 54, 32)
        pygame.draw.line(surf, line_col, (roof.x + 3, yy), (roof.right - 3, yy), max(1, int(2 * z)))
        offset = (r_i % 2) * int(14 * z)
        for x in range(roof.x + 6 + offset, roof.right - 6, int(26 * z)):
            pygame.draw.line(surf, dash_col, (x, yy + 1), (x, min(yy + row_h - 2, roof.bottom - 2)), max(1, int(2 * z)))
    # Конёк — широкая светлая полоса с тёмным кантом
    pygame.draw.rect(surf, (206, 160, 112), (roof.x, ridge_y - max(1, int(3 * z)), roof.w, max(2, int(7 * z))))
    pygame.draw.line(surf, (56, 34, 24), (roof.x, ridge_y + max(2, int(3 * z))), (roof.right, ridge_y + max(2, int(3 * z))), max(1, int(2 * z)))
    # Карниз + контур
    pygame.draw.line(surf, (64, 38, 26), (roof.x, roof.bottom - 3), (roof.right, roof.bottom - 3), max(2, int(3 * z)))
    pygame.draw.rect(surf, (64, 38, 26), roof, max(2, int(3 * z)), border_radius=max(2, int(3 * z)))
    # Стены
    wall = pygame.Rect(r.x, r.y + roof_h, w, h - roof_h)
    pygame.draw.rect(surf, (176, 150, 112), wall)
    pygame.draw.rect(surf, (128, 104, 76), wall, max(2, int(4 * z)))
    for i in range(6):
        yy = wall.y + int(wall.h * (i + 1) / 7)
        pygame.draw.line(surf, (152, 128, 94), (wall.x + 6, yy), (wall.right - 6, yy), max(1, int(2 * z)))
    # Дверной проём — чуть выше и шире игрока (56px спрайт): в него можно войти.
    door_w, door_h = 44, 56
    door = pygame.Rect(wall.centerx - int(door_w * z) // 2, wall.bottom - int(door_h * z) - int(2 * z),
                       int(door_w * z), int(door_h * z))
    pygame.draw.rect(surf, (30, 22, 18), door, border_radius=max(3, int(5 * z)))
    pygame.draw.rect(surf, (96, 70, 48), door, max(2, int(3 * z)), border_radius=max(3, int(5 * z)))
    # Створки двери (тёмные доски с щелью посередине).
    pygame.draw.line(surf, (52, 38, 28), (door.centerx, door.y + int(3 * z)), (door.centerx, door.bottom - int(3 * z)), max(1, int(2 * z)))
    # Ручка
    pygame.draw.circle(surf, (214, 190, 120), (door.right - int(8 * z), door.centery), max(1, int(3 * z)))


_BASIN_TILE_CACHE: dict[int, pygame.Surface] = {}


def _basin_tiles() -> tuple[pygame.Surface | None, pygame.Surface | None]:
    """Тайлы деревянного тазика с водой (Kenney Tiny Farm, `Tiles`, без полей):

    0110 — левая часть, 0111 — правая часть (по docs/story-mode-plan.ru.md).
    """
    for num in (110, 111):
        if num not in _BASIN_TILE_CACHE:
            p = asset("kenney_tiny-farm", "Tiles", f"tile_{num:04d}.png")
            if not p.exists():
                _BASIN_TILE_CACHE[num] = None
            else:
                try:
                    _BASIN_TILE_CACHE[num] = pygame.image.load(str(p)).convert_alpha()
                except Exception:
                    _BASIN_TILE_CACHE[num] = None
    return _BASIN_TILE_CACHE[110], _BASIN_TILE_CACHE[111]


# Пустой деревянный тазик (Kenney Tiny Farm 0098+0099) — День 2, когда вода закончилась.
_EMPTY_BASIN_CACHE: dict[int, pygame.Surface | None] = {}


def _empty_basin_tiles() -> tuple[pygame.Surface | None, pygame.Surface | None]:
    """Тайлы ПУСТОГО деревянного тазика (0098 — левая часть, 0099 — правая)."""
    for num in (98, 99):
        if num not in _EMPTY_BASIN_CACHE:
            p = asset("kenney_tiny-farm", "Tiles", f"tile_{num:04d}.png")
            if not p.exists():
                _EMPTY_BASIN_CACHE[num] = None
            else:
                try:
                    _EMPTY_BASIN_CACHE[num] = pygame.image.load(str(p)).convert_alpha()
                except Exception:
                    _EMPTY_BASIN_CACHE[num] = None
    return _EMPTY_BASIN_CACHE[98], _EMPTY_BASIN_CACHE[99]


def draw_basin(surf: pygame.Surface, camera, *, t: float = 0.0, water: bool = True) -> None:
    """Деревянный тазик рядом с сараем (тайлы Kenney ~96×48).

    ``water=True`` — тазик с водой (0110+0111, как в Дне 1); ``water=False`` —
    ПУСТОЙ тазик (0098+0099): в Дне 2 после второго набора воды он пустеет.

    Пиксель-арт масштабируется ближайшим соседом (без smoothscale-блюра),
    спрайт целиком — никаких «бегущих бликов» поверх."""
    x, y = camera.world_to_screen_xy(BASIN_X, BASIN_Y)
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    start, end = _basin_tiles() if water else _empty_basin_tiles()
    if start is not None and end is not None:
        tw = max(1, int(round(start.get_width() * 3 * z)))
        th = max(1, int(round(start.get_height() * 3 * z)))
        if tw > 0 and th > 0:
            total_w = tw * 2
            if x + total_w > 0 and x < surf.get_width() and y + th > 0 and y < surf.get_height():
                left = pygame.transform.scale(start, (tw, th))
                right = pygame.transform.scale(end, (tw, th))
                surf.blit(left, (x, y))
                surf.blit(right, (x + tw, y))
            return
    # Фоллбэк: деревянный овал, если тайлы не нашлись.
    r = pygame.Rect(x, y, int(BASIN_W * z), int(BASIN_H * z))
    if not r.colliderect(surf.get_rect()):
        return
    pygame.draw.rect(surf, (150, 110, 70), r, border_radius=max(4, int(10 * z)))
    if water:
        pygame.draw.ellipse(surf, (86, 168, 214), r.inflate(-int(14 * z), -int(16 * z)))
    else:
        pygame.draw.ellipse(surf, (96, 72, 48), r.inflate(-int(14 * z), -int(16 * z)))


def draw_beds(surf: pygame.Surface, camera, *, t: float = 0.0, dug: set[int] | None = None,
              highlight: set[int] | None = None, watered: set[int] | None = None) -> None:
    """Грядки справа от арены. dug — какие уже вскопаны, highlight — какие надо сделать,
    watered — какие уже политы (тёмная мокрая земля)."""
    dug = dug or set()
    highlight = highlight or set()
    watered = watered or set()
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    for i, bed in enumerate(bed_rects()):
        x, y = camera.world_to_screen_xy(bed.x, bed.y)
        w, h = int(bed.w * z), int(bed.h * z)
        r = pygame.Rect(x, y, w, h)
        if not r.colliderect(surf.get_rect()):
            continue
        # Земля
        base = (96, 66, 44) if i in dug else (128, 92, 62)
        if i in watered:
            base = (56, 46, 38) if i in dug else (86, 64, 46)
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
        if i in watered:
            # Мокрая земля: тёмные борозды + синеватый отблеск влаги
            for k in range(4):
                by = r.y + int(r.h * (k + 0.5) / 4)
                pygame.draw.line(surf, (34, 34, 46), (r.x + int(10 * z), by + int(2 * z)), (r.right - int(10 * z), by + int(2 * z)), max(1, int(2 * z)))
            she = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(she, (96, 140, 190, 46), she.get_rect(), border_radius=max(3, int(8 * z)))
            surf.blit(she, r.topleft)
        if i in highlight:
            pulse = 0.55 + 0.45 * math.sin(t * 5.0)
            col = (255, 232, 96)
            pygame.draw.rect(surf, col, r.inflate(int(10 * z), int(10 * z)), max(2, int(4 * z)),
                             border_radius=max(5, int(12 * z)))
            # Жёлтая заливка-подсветка
            glow = pygame.Surface((r.w + 20, r.h + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 232, 96, int(70 * pulse)), glow.get_rect(), border_radius=12)
            surf.blit(glow, (r.x - 10, r.y - 10))
