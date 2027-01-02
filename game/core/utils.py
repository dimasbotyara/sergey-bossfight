# -*- coding: utf-8 -*-
"""Математика, коллизии, интерполяция и аккуратные помощники отрисовки."""
from __future__ import annotations

import math
import random
import weakref
from collections import OrderedDict
from functools import lru_cache
from typing import Iterable, Sequence

import pygame

Color = tuple[int, int, int]

# ---------------------------------------------------------------------------
# Математика
# ---------------------------------------------------------------------------
TAU = math.pi * 2.0


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_vec(a: pygame.Vector2, b: pygame.Vector2, t: float) -> pygame.Vector2:
    return pygame.Vector2(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)


def approach(value: float, target: float, max_delta: float) -> float:
    if value < target:
        return min(target, value + max_delta)
    return max(target, value - max_delta)


def wrap_angle(a: float) -> float:
    """Угол в [-pi, pi]."""
    return (a + math.pi) % TAU - math.pi


def angle_diff(target: float, source: float) -> float:
    return wrap_angle(target - source)


def rotate_angle_towards(current: float, target: float, max_delta: float) -> float:
    d = angle_diff(target, current)
    if abs(d) <= max_delta:
        return wrap_angle(target)
    return wrap_angle(current + (max_delta if d > 0 else -max_delta))


def vec_from_angle(angle: float, length: float = 1.0) -> pygame.Vector2:
    return pygame.Vector2(math.cos(angle) * length, math.sin(angle) * length)


def safe_vec(vx: float, vy: float, length: float = 1.0) -> pygame.Vector2:
    v = pygame.Vector2(vx, vy)
    if v.length_squared() < 1e-9:
        return pygame.Vector2(1, 0) * length
    return v.normalize() * length


def rand_in_circle(rng: random.Random, center: pygame.Vector2, radius: float) -> pygame.Vector2:
    a = rng.uniform(0, TAU)
    r = radius * math.sqrt(rng.random())
    return center + pygame.Vector2(math.cos(a), math.sin(a)) * r


def rand_in_ring(
    rng: random.Random,
    center: pygame.Vector2,
    r_min: float,
    r_max: float,
) -> pygame.Vector2:
    a = rng.uniform(0, TAU)
    r = rng.uniform(r_min, r_max)
    return center + pygame.Vector2(math.cos(a), math.sin(a)) * r


def point_segment_distance(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    """Кратчайшее расстояние от точки P до отрезка AB (для лучей и линий!)."""
    vx, vy = x2 - x1, y2 - y1
    wx, wy = px - x1, py - y1
    vv = vx * vx + vy * vy
    if vv < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = (wx * vx + wy * vy) / vv
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    cx, cy = x1 + vx * t, y1 + vy * t
    return math.hypot(px - cx, py - cy)


def ray_segment_intersect_len(
    ox: float, oy: float, angle: float, max_dist: float, sx: float, sy: float, ex: float, ey: float
) -> float | None:
    """Длина вдоль луча от O до пересечения с отрезком SE (или None)."""
    dx, dy = math.cos(angle), math.sin(angle)
    ux, uy = ex - sx, ey - sy
    denom = dx * uy - dy * ux
    if abs(denom) < 1e-9:
        return None
    qx, qy = sx - ox, sy - oy
    t = (qx * uy - qy * ux) / denom
    u = (qx * dy - qy * dx) / denom
    if 0.0 <= t <= max_dist and 0.0 <= u <= 1.0:
        return t
    return None


def point_in_cone(
    px: float,
    py: float,
    ox: float,
    oy: float,
    direction: float,
    reach: float,
    half_angle: float,
) -> bool:
    """Проверка попадания точки (центра хитбокса) в сектор ближней атаки."""
    dx, dy = px - ox, py - oy
    dist_sq = dx * dx + dy * dy
    if dist_sq > reach * reach:
        return False
    if dist_sq < 1e-6:
        return True
    a = math.atan2(dy, dx)
    return abs(angle_diff(a, direction)) <= half_angle


def circle_overlaps_segment(
    cx: float, cy: float, cr: float, x1: float, y1: float, x2: float, y2: float, half_w: float
) -> bool:
    return point_segment_distance(cx, cy, x1, y1, x2, y2) < (cr + half_w)


def clamp_to_arena(pos: pygame.Vector2, margin: float = 0.0, center: pygame.Vector2 | None = None) -> pygame.Vector2:
    c = center if center is not None else pygame.Vector2(0, 0)
    off = pos - c
    limit = ARENA_SAFE_RADIUS - margin
    if off.length_squared() > limit * limit and off.length_squared() > 1e-9:
        return c + off.normalize() * limit
    return pos


ARENA_SAFE_RADIUS = 1235.0

# ---------------------------------------------------------------------------
# Easing (плавности)
# ---------------------------------------------------------------------------
def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * t


def ease_in_out(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2


def smoothstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def pulse(t: float, frequency: float = 1.0) -> float:
    return 0.5 + 0.5 * math.sin(t * TAU * frequency)


# ---------------------------------------------------------------------------
# Работа с поверхностями
# ---------------------------------------------------------------------------
def tint_surface(surface: pygame.Surface, color: tuple[int, int, int], factor: float) -> pygame.Surface:
    out = surface.copy()
    overlay = pygame.Surface(out.get_size(), pygame.SRCALPHA)
    overlay.fill((color[0], color[1], color[2], int(clamp(factor, 0, 1) * 255)))
    out.blit(overlay, (0, 0))
    return out


def colorize_surface(surface: pygame.Surface, color: tuple[int, int, int]) -> pygame.Surface:
    """Перекрасить поверхность в один цвет, сохранив альфу и shading.

    Яркость пикселя нормируется на самую яркую точку исходника: самый светлый
    пиксель становится ровно `color`, тени — тем же цветом темнее. Прозрачные
    пиксели остаются прозрачными. Используется для красных монеток Дня 3
    (`COIN_RED`): золотая иконка монет перекрашивается полностью в #e6482e.
    Поверхность должна быть невелика (иконки), работа попиксельная.
    """
    src = surface.convert_alpha()
    w, h = src.get_size()
    rows: list[list[tuple[int, int, int, int]]] = []
    max_lum = 0.0
    for y in range(h):
        row = []
        for x in range(w):
            r, g, b, a = src.get_at((x, y))
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if a > 0 and lum > max_lum:
                max_lum = lum
            row.append((r, g, b, a))
        rows.append(row)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    if max_lum <= 0.0:
        return out
    for y, row in enumerate(rows):
        for x, (_r, _g, _b, a) in enumerate(row):
            if a == 0:
                continue
            lum = 0.299 * _r + 0.587 * _g + 0.114 * _b
            k = lum / max_lum
            out.set_at((x, y), (int(round(color[0] * k)),
                                int(round(color[1] * k)),
                                int(round(color[2] * k)), a))
    return out


def add_white_flash(surface: pygame.Surface, alpha: int) -> pygame.Surface:
    alpha = int(clamp(alpha, 0, 255))
    if alpha <= 0:
        return surface
    out = surface.copy()
    f = pygame.Surface(out.get_size(), pygame.SRCALPHA)
    f.fill((255, 255, 255, alpha))
    out.blit(f, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


_PANEL_SHADOW_CACHE: OrderedDict[tuple[int, int, int], pygame.Surface] = OrderedDict()
_WRAP_TEXT_CACHE: OrderedDict[tuple, tuple[str, ...]] = OrderedDict()
_OUTLINE_OFFSETS_CACHE: dict[int, tuple[tuple[int, int], ...]] = {}
_TEXT_COMPOSITE_CACHE: OrderedDict[tuple, tuple[pygame.Surface, int, int, int, int]] = OrderedDict()


def _outline_offsets(outline: int) -> tuple[tuple[int, int], ...]:
    cached = _OUTLINE_OFFSETS_CACHE.get(outline)
    if cached is not None:
        return cached
    lim = outline * outline + 1
    offs = tuple(
        (dx, dy)
        for dx in range(-outline, outline + 1)
        for dy in range(-outline, outline + 1)
        if dx * dx + dy * dy <= lim and (dx or dy)
    )
    _OUTLINE_OFFSETS_CACHE[outline] = offs
    return offs


def _fast_color_key(c) -> tuple:
    if isinstance(c, tuple):
        return (c[0], c[1], c[2], 255) if len(c) == 3 else c
    return tuple(pygame.Color(c))


def draw_round_panel(
    surf: pygame.Surface,
    rect: pygame.Rect | tuple[int, int, int, int],
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    border: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
    radius: int = 12,
    width: int = 2,
    shadow: bool = True,
) -> None:
    r = pygame.Rect(rect)
    if _panel_cacheable(surf, r, fill, border, width):
        cp = _panel_surface(r.w, r.h, fill, border, radius, width, shadow)
        surf.blit(cp, (r.x - 8, r.y) if shadow else r.topleft)
        _occlude_native(surf, r, radius)
        return
    if shadow:
        skey = (r.w, r.h, radius)
        sh = _PANEL_SHADOW_CACHE.get(skey)
        if sh is None:
            sh = pygame.Surface((r.w + 16, r.h + 16), pygame.SRCALPHA)
            pygame.draw.rect(sh, (0, 0, 0, 95), sh.get_rect(), border_radius=radius + 3)
            if len(_PANEL_SHADOW_CACHE) >= 256:
                _PANEL_SHADOW_CACHE.popitem(last=False)
            _PANEL_SHADOW_CACHE[skey] = sh
        else:
            _PANEL_SHADOW_CACHE.move_to_end(skey)
        surf.blit(sh, (r.x - 8, r.y - 5 + 5))
    pygame.draw.rect(surf, fill, r, border_radius=radius)
    if border is not None and width > 0:
        pygame.draw.rect(surf, border, r, width=width, border_radius=radius)
    _occlude_native(surf, r, radius)


def _occlude_native(surf: pygame.Surface, r: pygame.Rect, radius: int) -> None:
    from game.core.native_text import active_overlay_for
    ov = active_overlay_for(surf)
    if ov is not None:
        ov.occlude_rect(r, radius=radius)


# Готовые панели (тень + заливка + рамка) для непрозрачного холста: один блит вместо 2–3 вызовов рисования.
_PANEL_CACHE: "OrderedDict[tuple, pygame.Surface]" = OrderedDict()
_PANEL_CACHE_MAX_PX = 6_000_000          # суммарная площадь кэша (пикселей), чтобы не раздувать память
_PANEL_CACHE_ITEM_MAX_PX = 700_000       # крупные модалки не кэшируем (их и так мало)


# Чистые offscreen-буферы анимаций (модалки, музеи): под панелью всегда прозрачно,
# поэтому кэш панелей можно безопасно использовать и на SRCALPHA-цели.
_PANEL_CACHE_ALLOWED: "weakref.WeakSet[pygame.Surface]" = weakref.WeakSet()


def allow_panel_cache(surf: pygame.Surface) -> None:
    """Разрешает `_panel_cacheable` для этого переиспользуемого прозрачного буфера."""
    _PANEL_CACHE_ALLOWED.add(surf)


def _panel_cacheable(surf: pygame.Surface, r: pygame.Rect, fill, border, width: int) -> bool:
    if (surf.get_flags() & pygame.SRCALPHA) and surf not in _PANEL_CACHE_ALLOWED:
        return False
    if len(fill) != 3 or (border is not None and (len(border) != 3 or width <= 0)):
        return False
    if r.w <= 0 or r.h <= 0 or (r.w + 16) * (r.h + 16) > _PANEL_CACHE_ITEM_MAX_PX:
        return False
    return True


def _panel_surface(w: int, h: int, fill, border, radius: int, width: int, shadow: bool) -> pygame.Surface:
    key = (w, h, tuple(fill), None if border is None else tuple(border), radius, width, shadow)
    cp = _PANEL_CACHE.get(key)
    if cp is not None:
        _PANEL_CACHE.move_to_end(key)
        return cp
    if shadow:
        cp = pygame.Surface((w + 16, h + 16), pygame.SRCALPHA)
        sh = pygame.Surface((w + 16, h + 16), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 95), sh.get_rect(), border_radius=radius + 3)
        cp.blit(sh, (0, 0))
        body = pygame.Rect(8, 0, w, h)
    else:
        cp = pygame.Surface((w, h), pygame.SRCALPHA)
        body = pygame.Rect(0, 0, w, h)
    pygame.draw.rect(cp, (*fill, 255), body, border_radius=radius)
    if border is not None and width > 0:
        pygame.draw.rect(cp, (*border, 255), body, width=width, border_radius=radius)
    _PANEL_CACHE[key] = cp
    total = sum(v.get_width() * v.get_height() for v in _PANEL_CACHE.values())
    while total > _PANEL_CACHE_MAX_PX and len(_PANEL_CACHE) > 1:
        _, old = _PANEL_CACHE.popitem(last=False)
        total -= old.get_width() * old.get_height()
    return cp


def make_vertical_gradient(size: tuple[int, int], top: Color, bottom: Color) -> pygame.Surface:
    w, h = max(1, size[0]), max(1, size[1])
    surf = pygame.Surface((w, h))
    span = max(1, h - 1)
    for y in range(h):
        t = y / span
        c = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.line(surf, c, (0, y), (w, y))
    return surf


_SMOOTH_SCALE_CACHE: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()
_ALPHA_CACHE: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def get_smooth_scaled(surf: pygame.Surface, size: tuple[int, int]) -> pygame.Surface:
    """Кэширует `smoothscale` по слабой ссылке на исходную поверхность (без утечек и id()-коллизий).

    Возвращаемую поверхность нельзя изменять на месте (read-only для blit).
    """
    w = max(1, int(size[0]))
    h = max(1, int(size[1]))
    if surf.get_size() == (w, h):
        return surf
    try:
        sub = _SMOOTH_SCALE_CACHE.get(surf)
        if sub is None:
            sub = OrderedDict()
            _SMOOTH_SCALE_CACHE[surf] = sub
        key = (w, h)
        cached = sub.get(key)
        if cached is not None:
            sub.move_to_end(key)
            return cached
        out = pygame.transform.smoothscale(surf, key)
        if len(sub) >= 16:
            sub.popitem(last=False)
        sub[key] = out
        return out
    except TypeError:
        return pygame.transform.smoothscale(surf, (w, h))


def zoom_scaled(surf: pygame.Surface, zoom: float) -> pygame.Surface:
    """Спрайт МИРОВОГО объекта в масштабе камеры (`camera.zoom`).

    Нужен для Shift-отдаления: камера показывает больше мира, поэтому вместе с
    землёй, забором и домом должны уменьшаться и спрайты (игрок, деревья, кусты,
    цветы, Сергей). Раньше масштабировались только координаты, а картинки
    блитились в натуральную величину — и при отдалении объекты «раздувались»
    относительно мира и выглядели как «всё увеличилось».

    Масштаб кэшируется (`get_smooth_scaled`), при `zoom == 1.0` возвращается
    исходная поверхность без копирования.
    """
    try:
        z = float(zoom)
    except (TypeError, ValueError):
        return surf
    if not math.isfinite(z) or z <= 0.0 or abs(z - 1.0) < 1e-4:
        return surf
    return get_smooth_scaled(
        surf,
        (max(1, int(round(surf.get_width() * z))), max(1, int(round(surf.get_height() * z)))),
    )


def fade_alpha_inplace(surf: pygame.Surface, alpha: int) -> pygame.Surface:
    """Умножает альфу **временной** SRCALPHA-поверхности на place (без копии и NumPy).

    Используется для кадров анимаций, где поверхность только что создана
    (`pygame.transform.scale`) и больше нигде не переиспользуется.
    """
    a = max(0, min(255, int(alpha)))
    if a >= 255 or not (surf.get_flags() & pygame.SRCALPHA):
        return surf
    if a <= 0:
        surf.fill((0, 0, 0, 0))
        return surf
    # SDL-блит с BLEND_RGBA_MULT: один проход на C, идентичен умножению альфы на a/255.
    surf.fill((255, 255, 255, a), special_flags=pygame.BLEND_RGBA_MULT)
    return surf


def apply_alpha_safe(surf: pygame.Surface, alpha: int) -> pygame.Surface:
    """Кроссплатформенно умножает прозрачность SRCALPHA-поверхности без `set_alpha()`.

    На Linux (SDL 2.32 / sdl2-compat поверх SDL3) вызов `set_alpha()` на поверхности
    с попиксельной альфой (`SRCALPHA`) может сбрасывать маску прозрачности в чёрный
    прямоугольник или игнорировать глобальную альфу. Умножение через
    `BLEND_RGBA_MULT` одинаково работает на Windows, Linux и macOS и не требует
    прохода по пикселям в Python/NumPy.
    """
    a = max(0, min(255, int(alpha)))
    if a >= 255:
        return surf
    w, h = surf.get_size()
    if a <= 0 or w <= 0 or h <= 0:
        return pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
    out = surf.copy()
    if out.get_flags() & pygame.SRCALPHA:
        return fade_alpha_inplace(out, a)
    try:
        out = out.convert_alpha()
        return fade_alpha_inplace(out, a)
    except pygame.error:
        buf = bytearray(pygame.image.tobytes(surf, "RGBA"))
        for i in range(3, len(buf), 4):
            buf[i] = (buf[i] * a) // 255
        fallback = pygame.image.frombuffer(bytes(buf), (w, h), "RGBA")
        try:
            return fallback.convert_alpha()
        except pygame.error:
            return fallback


def apply_alpha_cached(surf: pygame.Surface, alpha: int) -> pygame.Surface:
    """Кэшированная обёртка над `apply_alpha_safe` для неизменяемых спрайтов (без утечек).

    Возвращаемую поверхность нельзя изменять на месте (read-only для blit).
    """
    a = max(0, min(255, int(alpha)))
    if a >= 255:
        return surf
    try:
        sub = _ALPHA_CACHE.get(surf)
        if sub is None:
            sub = OrderedDict()
            _ALPHA_CACHE[surf] = sub
        cached = sub.get(a)
        if cached is not None:
            sub.move_to_end(a)
            return cached
        out = apply_alpha_safe(surf, a)
        if len(sub) >= 32:
            sub.popitem(last=False)
        sub[a] = out
        return out
    except TypeError:
        return apply_alpha_safe(surf, a)


@lru_cache(maxsize=256)
def get_glow_surface(radius: int, color: Color) -> pygame.Surface:
    """Кэшированная мягкая аура (не требует SDL-специфичных блендов)."""
    r = max(2, int(radius))
    surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
    cx = cy = r + 2
    steps = 10
    for i in range(steps, 0, -1):
        rr = int(r * i / steps)
        alpha = int(15 * ((steps - i + 1) / steps) ** 1.6)
        pygame.draw.circle(surf, (color[0], color[1], color[2], alpha), (cx, cy), rr)
    return surf


def draw_bar(
    surf: pygame.Surface,
    rect: pygame.Rect | tuple[int, int, int, int],
    frac: float,
    fill: Color,
    back: Color = (30, 32, 46),
    border: Color = (225, 232, 250),
    radius: int = 5,
    border_w: int = 2,
) -> None:
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, back, r, border_radius=radius)
    w = int(round(r.w * clamp(frac, 0.0, 1.0)))
    if w > 0:
        inner = pygame.Rect(r.x, r.y, w, r.h)
        if inner.w >= radius:
            pygame.draw.rect(surf, fill, inner, border_radius=radius)
        else:
            pygame.draw.rect(surf, fill, inner)
    if border_w > 0:
        pygame.draw.rect(surf, border, r, width=border_w, border_radius=radius)
    from game.core.native_text import active_overlay_for
    ov = active_overlay_for(surf)
    if ov is not None:
        ov.occlude_rect(r, radius=radius)


# ---------------------------------------------------------------------------
# Текст и перенос строк
# ---------------------------------------------------------------------------
def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    """Аккуратный перенос по словам с запасным разрывом очень длинного слова."""
    if max_width <= 10:
        return [text]
    wkey = (getattr(font, "_serial", id(font)), text, max_width)
    cached = _WRAP_TEXT_CACHE.get(wkey)
    if cached is not None:
        _WRAP_TEXT_CACHE.move_to_end(wkey)
        return list(cached)
    result: list[str] = []
    for paragraph in text.split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            result.append("")
            continue
        words = paragraph.split(" ")
        line = ""
        for word in words:
            candidate = word if not line else f"{line} {word}"
            if font.size(candidate)[0] <= max_width:
                line = candidate
                continue
            if line:
                result.append(line)
                line = ""
            # Слово длиннее строки — режем по символам.
            if font.size(word)[0] > max_width:
                chunk = ""
                for ch in word:
                    test = chunk + ch
                    if font.size(test)[0] <= max_width:
                        chunk = test
                    else:
                        if chunk:
                            result.append(chunk)
                        chunk = ch
                line = chunk
            else:
                line = word
        if line:
            result.append(line)
    if len(_WRAP_TEXT_CACHE) >= 2048:
        _WRAP_TEXT_CACHE.popitem(last=False)
    _WRAP_TEXT_CACHE[wkey] = tuple(result)
    return result


def draw_text(
    surf: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    pos: tuple[float, float],
    color: Color = (255, 255, 255),
    anchor: str = "topleft",
    shadow: bool = False,
    outline: int = 0,
    outline_color: Color = (12, 14, 24),
) -> pygame.Rect:
    """Отрисовка текста с якорем (topleft, center, midtop, midbottom, topright...)."""
    from game.core.native_text import active_overlay_for
    ov = active_overlay_for(surf)
    if ov is not None and ov.is_vector_font(font):
        w_t, h_t = font.size(text)
        rect = pygame.Rect(0, 0, w_t, h_t)
        setattr(rect, anchor, (int(round(pos[0])), int(round(pos[1]))))
        if ov.draw_text(font, text, pos, color, anchor=anchor, shadow=shadow, outline=outline, outline_color=outline_color):
            return rect
    render_fn = getattr(font, "render_cached", font.render)
    if not shadow and outline <= 0:
        img = render_fn(text, True, color)
        rect = img.get_rect()
        setattr(rect, anchor, (int(round(pos[0])), int(round(pos[1]))))
        surf.blit(img, rect)
        return rect

    f_serial = getattr(font, "_serial", id(font))
    ckey = (
        f_serial,
        text,
        _fast_color_key(color),
        shadow,
        outline,
        _fast_color_key(outline_color) if outline > 0 else None,
    )
    entry = _TEXT_COMPOSITE_CACHE.get(ckey)
    if entry is not None:
        _TEXT_COMPOSITE_CACHE.move_to_end(ckey)
        comp, pad_l, pad_t, base_w, base_h = entry
        rect = pygame.Rect(0, 0, base_w, base_h)
        setattr(rect, anchor, (int(round(pos[0])), int(round(pos[1]))))
        surf.blit(comp, (rect.x - pad_l, rect.y - pad_t))
        return rect

    img = render_fn(text, True, color)
    base_w, base_h = img.get_size()
    pad_l = outline
    pad_t = outline
    pad_r = max(outline, 2 if shadow else 0)
    pad_b = max(outline, 3 if shadow else 0)
    comp = pygame.Surface((base_w + pad_l + pad_r, base_h + pad_t + pad_b), pygame.SRCALPHA)
    if shadow:
        sh = render_fn(text, True, (0, 0, 0))
        comp.blit(sh, (pad_l + 2, pad_t + 3))
    if outline > 0:
        oimg = render_fn(text, True, outline_color)
        for dx, dy in _outline_offsets(outline):
            comp.blit(oimg, (pad_l + dx, pad_t + dy))
    comp.blit(img, (pad_l, pad_t))
    if len(_TEXT_COMPOSITE_CACHE) >= 2048:
        _TEXT_COMPOSITE_CACHE.popitem(last=False)
    _TEXT_COMPOSITE_CACHE[ckey] = (comp, pad_l, pad_t, base_w, base_h)

    rect = pygame.Rect(0, 0, base_w, base_h)
    setattr(rect, anchor, (int(round(pos[0])), int(round(pos[1]))))
    surf.blit(comp, (rect.x - pad_l, rect.y - pad_t))
    return rect


def draw_text_lines(
    surf: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    pos: tuple[int, int],
    max_width: int,
    color: Color = (240, 244, 255),
    line_height: int | None = None,
    max_lines: int | None = None,
    anchor: str = "topleft",
    line_gap: int = 4,
) -> int:
    lines = wrap_text(font, text, max_width)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        if lines:
            last = lines[-1]
            while last and font.size(last + "…")[0] > max_width:
                last = last[:-1]
            lines[-1] = last + "…"
    lh = line_height if line_height is not None else font.get_height() + max(0, int(line_gap))
    for i, ln in enumerate(lines):
        draw_text(surf, font, ln, (pos[0], pos[1] + i * lh), color, anchor=anchor)
    return len(lines) * lh


def format_clock(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"


def format_num(n: int | float) -> str:
    return f"{int(n):,}".replace(",", " ")


# ---------------------------------------------------------------------------
# Простые вспомогательные структуры времени
# ---------------------------------------------------------------------------
class TimerList:
    """Мини-таймлайн для атак: добавляешь (задержка, callable), шаг проходит по dt."""

    def __init__(self) -> None:
        self.events: list[list] = []
        self.time = 0.0

    def add(self, delay: float, fn, *args, **kwargs) -> None:
        self.events.append([float(delay), False, fn, args, kwargs])
        self.events.sort(key=lambda e: e[0])

    def update(self, dt: float) -> None:
        self.time += dt
        for ev in self.events:
            if not ev[1] and self.time >= ev[0]:
                ev[1] = True
                ev[2](*ev[3], **ev[4])

    def clear(self) -> None:
        self.events.clear()


class Cooldown:
    def __init__(self, duration: float = 1.0) -> None:
        self.duration = duration
        self.value = 0.0

    def update(self, dt: float) -> None:
        self.value = max(0.0, self.value - dt)

    def ready(self) -> bool:
        return self.value <= 0.0

    def trigger(self, duration: float | None = None) -> None:
        self.value = self.duration if duration is None else duration
