# -*- coding: utf-8 -*-
"""Математика, коллизии, интерполяция и аккуратные помощники отрисовки."""
from __future__ import annotations

import math
import random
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


def add_white_flash(surface: pygame.Surface, alpha: int) -> pygame.Surface:
    alpha = int(clamp(alpha, 0, 255))
    if alpha <= 0:
        return surface
    out = surface.copy()
    f = pygame.Surface(out.get_size(), pygame.SRCALPHA)
    f.fill((255, 255, 255, alpha))
    out.blit(f, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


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
    if shadow:
        sh = pygame.Surface((r.w + 16, r.h + 16), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 95), sh.get_rect(), border_radius=radius + 3)
        surf.blit(sh, (r.x - 8, r.y - 5 + 5))
    pygame.draw.rect(surf, fill, r, border_radius=radius)
    if border is not None and width > 0:
        pygame.draw.rect(surf, border, r, width=width, border_radius=radius)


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


# ---------------------------------------------------------------------------
# Текст и перенос строк
# ---------------------------------------------------------------------------
def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    """Аккуратный перенос по словам с запасным разрывом очень длинного слова."""
    if max_width <= 10:
        return [text]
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
    img = font.render(text, True, color)
    rect = img.get_rect()
    setattr(rect, anchor, (int(round(pos[0])), int(round(pos[1]))))
    if shadow:
        sh = font.render(text, True, (0, 0, 0))
        surf.blit(sh, rect.move(2, 3))
    if outline > 0:
        oc = outline_color
        for dx in range(-outline, outline + 1):
            for dy in range(-outline, outline + 1):
                if dx * dx + dy * dy <= outline * outline + 1 and (dx or dy):
                    oimg = font.render(text, True, oc)
                    surf.blit(oimg, rect.move(dx, dy))
    surf.blit(img, rect)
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
) -> int:
    lines = wrap_text(font, text, max_width)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        if lines:
            last = lines[-1]
            while last and font.size(last + "…")[0] > max_width:
                last = last[:-1]
            lines[-1] = last + "…"
    lh = line_height or (font.get_height() + 4)
    for i, ln in enumerate(lines):
        draw_text(surf, font, ln, (pos[0], pos[1] + i * lh), color)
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
