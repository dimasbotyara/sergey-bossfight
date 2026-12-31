# -*- coding: utf-8 -*-
"""Кэшированные визуальные эффекты и улучшенные телеграфы атак/снарядов.

Все тяжёлые градиенты, кляксы и спрайты строятся один раз в памяти и кэшируются,
чтобы картинка выглядела сочно и цельно без просадок FPS.
"""
from __future__ import annotations

import math

import pygame

_ORB_CACHE: dict[tuple, pygame.Surface] = {}
_PUDDLE_CACHE: dict[tuple, pygame.Surface] = {}
_TNT_CACHE: pygame.Surface | None = None
_FLAME_CACHE: dict[int, pygame.Surface] = {}


def _clamp_c(v: float) -> int:
    return max(0, min(255, int(round(v))))


def _mix_c(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        _clamp_c(a[0] + (b[0] - a[0]) * t),
        _clamp_c(a[1] + (b[1] - a[1]) * t),
        _clamp_c(a[2] + (b[2] - a[2]) * t),
    )


def draw_dash_corridor(
    surf: pygame.Surface,
    c0: tuple[float, float],
    c1: tuple[float, float],
    width: float,
    progress: float,
    time_s: float,
    *,
    fill_color: tuple[int, int, int] = (255, 58, 76),
    edge_color: tuple[int, int, int] = (255, 198, 168),
    chevron_color: tuple[int, int, int] = (255, 236, 210),
    flash_final: bool = True,
    dashed: bool = False,
) -> None:
    """Полупрозрачный коридор рывка/тарана с бегущими шевронами и полосой зарядки."""
    dx = c1[0] - c0[0]
    dy = c1[1] - c0[1]
    length = math.hypot(dx, dy)
    if length < 4.0 or width < 4.0:
        return
    ang_deg = math.degrees(math.atan2(dy, dx))
    prg = max(0.0, min(1.0, progress))
    w_i = max(8, int(round(width)))
    l_i = max(8, int(round(length)))
    pad = 8
    buf = pygame.Surface((l_i + pad * 2, w_i + pad * 2), pygame.SRCALPHA)
    cy = pad + w_i * 0.5
    half_w = w_i * 0.5
    top_y = pad
    bot_y = pad + w_i

    # Полупрозрачная основа коридора (трава и персонажи сквозь неё отлично читаются):
    base_a = int(52 + 34 * prg)
    pygame.draw.rect(buf, (*fill_color, base_a), (pad, top_y, l_i, w_i), border_radius=max(6, w_i // 4))

    # Заполняющая полоса зарядки от старта к концу коридора:
    fill_len = int(round(l_i * prg))
    if fill_len > 6:
        hot = flash_final and prg > 0.78
        f_col = (255, 232, 138) if hot else _mix_c(fill_color, (255, 255, 255), 0.25)
        f_a = 128 if hot else int(66 + 44 * prg)
        pygame.draw.rect(buf, (*f_col, f_a), (pad, top_y + 3, fill_len, max(2, w_i - 6)), border_radius=max(4, w_i // 4))

    # Бегущие шевроны направления (>>>) полигоном без альфа-шва на вершине:
    spacing = max(36, int(w_i * 0.58))
    scroll = (time_s * 170.0) % spacing
    chev_h = max(8.0, half_w * 0.56)
    chev_w = max(12.0, half_w * 0.34)
    chev_t = max(3.0, w_i * 0.068)
    x = pad + scroll - spacing
    while x < pad + l_i + chev_w:
        tip = x + chev_w
        if pad <= x and tip + chev_t <= pad + l_i:
            alpha = 185 if (x - pad) <= fill_len else 110
            poly = [
                (x, cy - chev_h),
                (tip, cy),
                (x, cy + chev_h),
                (x + chev_t, cy + chev_h),
                (tip + chev_t, cy),
                (x + chev_t, cy - chev_h),
            ]
            pygame.draw.polygon(buf, (*chevron_color, alpha), poly)
        x += spacing

    # Чёткие боковые рельсы и аккуратная рамка по краю:
    hot_flash = flash_final and prg > 0.78 and int(time_s * 22) % 2 == 0
    ec = (255, 250, 220, 245) if hot_flash else (*edge_color, 215)
    rw = 4 if hot_flash else 3
    br = max(6, w_i // 4)
    if dashed:
        dash = 22
        gap = 14
        sx = pad
        while sx < pad + l_i:
            ex = min(pad + l_i, sx + dash)
            pygame.draw.line(buf, ec, (sx, top_y + 2), (ex, top_y + 2), rw)
            pygame.draw.line(buf, ec, (sx, bot_y - 2), (ex, bot_y - 2), rw)
            sx += dash + gap
        cap_w = max(8, min(l_i - 4, int(half_w * 1.0)))
        pygame.draw.arc(buf, ec, (pad + l_i - cap_w, top_y + 2, cap_w, max(4, w_i - 4)), -math.pi / 2, math.pi / 2, rw)
    else:
        pygame.draw.rect(buf, ec, (pad, top_y, l_i, w_i), width=rw, border_radius=br)

    # Центральная тонкая направляющая:
    pygame.draw.line(buf, (*chevron_color, 95), (pad + 10, cy), (pad + l_i - 12, cy), 2)

    rot = pygame.transform.rotate(buf, -ang_deg)
    mid_x = (c0[0] + c1[0]) * 0.5
    mid_y = (c0[1] + c1[1]) * 0.5
    surf.blit(rot, rot.get_rect(center=(int(round(mid_x)), int(round(mid_y)))))


def get_orb_sprite(color: tuple[int, int, int], radius: int) -> pygame.Surface:
    """Кэшированный многослойный плазменный орб (чёткий тёмный обод + свечение + ядро)."""
    r = max(5, int(radius))
    col = (int(color[0]), int(color[1]), int(color[2]))
    key = ("orb", col, r)
    cached = _ORB_CACHE.get(key)
    if cached is not None:
        return cached
    if len(_ORB_CACHE) > 256:
        _ORB_CACHE.clear()
    pad = max(6, int(r * 0.55))
    size = (r + pad) * 2
    c = r + pad
    sf = pygame.Surface((size, size), pygame.SRCALPHA)
    # Мягкое внешнее свечение:
    pygame.draw.circle(sf, (*col, 48), (c, c), r + pad - 1)
    pygame.draw.circle(sf, (*col, 92), (c, c), r + max(2, pad // 2))
    # Тёмный контрастный ободок, чтобы снаряд читался и на траве, и на вспышках:
    dark = _mix_c(col, (14, 14, 24), 0.78)
    pygame.draw.circle(sf, (*dark, 255), (c, c), r + 2)
    # Многослойное градиентное тело:
    rings = [
        (r, _mix_c(col, (20, 20, 42), 0.28)),
        (max(3, int(r * 0.86)), col),
        (max(2, int(r * 0.64)), _mix_c(col, (255, 255, 255), 0.35)),
        (max(2, int(r * 0.38)), _mix_c(col, (255, 255, 255), 0.82)),
    ]
    for rr, rc in rings:
        pygame.draw.circle(sf, (*rc, 255), (c, c), rr)
    # Чёткий блик и крошечная встречная искра:
    pygame.draw.circle(sf, (255, 255, 255, 255), (c - max(1, r // 3), c - max(1, r // 3)), max(2, r // 4))
    pygame.draw.circle(sf, (*_mix_c(col, (255, 255, 255), 0.65), 190), (c + max(1, r // 3), c + max(1, r // 3)), max(1, r // 6))
    _ORB_CACHE[key] = sf
    return sf


def draw_split_orb(surf: pygame.Surface, sx: int, sy: int, r: int, spin_deg: float, color=None) -> None:
    """Зелёная разделяющаяся капсула с вращающимися светящимися ядрами внутри."""
    base_col = color or (96, 255, 168)
    base = get_orb_sprite(base_col, r)
    surf.blit(base, base.get_rect(center=(sx, sy)))
    a0 = math.radians(spin_deg)
    # Три орбитальных «зародыша» со светящимся следом:
    for k in range(3):
        ang = a0 + k * (math.tau / 3.0)
        dist = r * 0.48
        px = sx + math.cos(ang) * dist
        py = sy + math.sin(ang) * dist
        tx = sx + math.cos(ang - 0.55) * dist
        ty = sy + math.sin(ang - 0.55) * dist
        pygame.draw.line(surf, (185, 255, 220), (tx, ty), (px, py), 2)
        dot_r = max(2, r // 4)
        pygame.draw.circle(surf, (24, 96, 62), (int(px), int(py)), dot_r + 1)
        pygame.draw.circle(surf, (245, 255, 248), (int(px), int(py)), dot_r)
    # Пульсирующее тонкое внешнее кольцо-мембрана:
    rr = r + 4 + int(round(math.sin(a0 * 2.0) * 1.5))
    pygame.draw.circle(surf, (185, 255, 215), (sx, sy), max(4, rr), width=1)


def draw_neuro_orb(surf: pygame.Surface, sx: int, sy: int, r: int, spin_deg: float) -> None:
    """Самонаводящийся нейро-орб: сияющая сфера + две встречные орбиты."""
    base = get_orb_sprite((190, 108, 255), r)
    surf.blit(base, base.get_rect(center=(sx, sy)))
    a0 = math.radians(spin_deg)
    rr1 = r + 6
    box1 = (sx - rr1, sy - rr1, rr1 * 2, rr1 * 2)
    for k in range(3):
        sa = a0 + k * 2.094
        pygame.draw.arc(surf, (255, 196, 255), box1, sa, sa + 1.05, 3)
    rr2 = r + 3
    box2 = (sx - rr2, sy - rr2, rr2 * 2, rr2 * 2)
    for k in range(2):
        sa = -a0 * 1.3 + k * math.pi
        pygame.draw.arc(surf, (130, 232, 255), box2, sa, sa + 1.15, 2)


def get_tnt_sprite() -> pygame.Surface:
    """Кэшированный спрайт связки динамита (вместо плоских прямоугольников)."""
    global _TNT_CACHE
    if _TNT_CACHE is not None:
        return _TNT_CACHE
    sf = pygame.Surface((64, 62), pygame.SRCALPHA)
    # Мягкая тень у основания:
    pygame.draw.ellipse(sf, (24, 16, 18, 120), (8, 48, 48, 12))
    # Три объёмные шашки с бликом и тенью:
    for ox, shift_y in ((-13, 1), (0, -1), (13, 1)):
        rx = 25 + ox
        ry = 18 + shift_y
        pygame.draw.rect(sf, (92, 16, 22), (rx - 1, ry - 1, 15, 36), border_radius=5)
        pygame.draw.rect(sf, (206, 36, 48), (rx, ry, 13, 34), border_radius=4)
        pygame.draw.rect(sf, (242, 74, 82), (rx + 2, ry + 2, 4, 30), border_radius=2)
        pygame.draw.rect(sf, (148, 22, 32), (rx + 9, ry + 2, 3, 30), border_radius=2)
        # Верхний торец шашки:
        pygame.draw.ellipse(sf, (246, 118, 112), (rx, ry - 2, 13, 6))
        pygame.draw.ellipse(sf, (108, 18, 24), (rx, ry - 2, 13, 6), 1)
    # Ленты стяжки и центральная табличка:
    pygame.draw.rect(sf, (38, 32, 38), (9, 27, 46, 11), border_radius=3)
    pygame.draw.rect(sf, (84, 76, 86), (9, 28, 46, 3), border_radius=2)
    pygame.draw.rect(sf, (248, 232, 198), (15, 25, 34, 14), border_radius=3)
    pygame.draw.rect(sf, (124, 30, 34), (15, 25, 34, 14), 1, border_radius=3)
    # Пиксельно-чистые буквы TNT:
    from game.core.config import FONT_FACES, asset
    from game.core.pixel_font import load_font
    fnt = load_font(asset(*FONT_FACES["pixeloid"]), 9)  # Pixeloid на кратной сетке 9
    lbl = fnt.render("TNT", True, (176, 20, 32))
    sf.blit(lbl, lbl.get_rect(center=(32, 33)))
    # Изогнутый плетёный фитиль:
    fuse_pts = [(32, 16), (34, 10), (41, 6), (48, 9)]
    pygame.draw.lines(sf, (76, 54, 36), False, fuse_pts, 4)
    pygame.draw.lines(sf, (206, 172, 120), False, fuse_pts, 2)
    _TNT_CACHE = sf
    return sf


def draw_spark_star(surf: pygame.Surface, cx: int, cy: int, outer_r: float, color: tuple[int, int, int], core=(255, 255, 240)) -> None:
    """Четырёхлучевая яркая звезда-искра (фитиль, дульный блик, парирование)."""
    r = max(4.0, float(outer_r))
    ri = r * 0.28
    pts = [
        (cx, cy - r), (cx + ri, cy - ri),
        (cx + r, cy), (cx + ri, cy + ri),
        (cx, cy + r), (cx - ri, cy + ri),
        (cx - r, cy), (cx - ri, cy - ri),
    ]
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.circle(surf, core, (cx, cy), max(2, int(r * 0.28)))


def get_flame_sprite(size_bucket: int = 32) -> pygame.Surface:
    """Кэшированный мягкий многослойный язык пламени вместо плоских треугольников."""
    s = max(16, int(size_bucket))
    cached = _FLAME_CACHE.get(s)
    if cached is not None:
        return cached
    h = int(s * 1.45)
    sf = pygame.Surface((s, h), pygame.SRCALPHA)
    cx = s * 0.5
    base_y = h - 4
    # Внешнее свечение:
    pygame.draw.ellipse(sf, (255, 110, 24, 65), (1, int(h * 0.32), s - 2, int(h * 0.68)))

    def _drop(scale_x: float, scale_y: float, col: tuple[int, int, int, int]) -> None:
        pts = []
        steps = 16
        hw = s * 0.42 * scale_x
        hh = (h - 8) * scale_y
        for i in range(steps):
            t = i / float(steps) * math.tau
            px = cx + math.sin(t) * hw * (0.55 + 0.45 * math.cos(t * 0.5 - 0.3))
            if math.cos(t) < 0:
                py = base_y - (1.0 - math.cos(t)) * 0.5 * hh
            else:
                py = base_y - (1.0 - math.cos(t)) * 0.26 * hh
            pts.append((px, py))
        pygame.draw.polygon(sf, col, pts)

    _drop(1.00, 1.00, (242, 74, 18, 225))
    _drop(0.76, 0.78, (255, 152, 32, 238))
    _drop(0.48, 0.54, (255, 226, 92, 248))
    _drop(0.24, 0.30, (255, 250, 220, 255))
    _FLAME_CACHE[s] = sf
    return sf


def get_puddle_sprite(
    kind: str,
    radius: int,
    ry_factor: float,
    seed: int,
) -> pygame.Surface:
    """Органическая клякса лужи (лимон / лимонад / томатный сок) с кэшем по сиду."""
    rx = max(12, int(round(radius)))
    ry = max(8, int(round(radius * ry_factor)))
    variant = int(seed) % 6
    key = (kind, rx, ry, variant)
    cached = _PUDDLE_CACHE.get(key)
    if cached is not None:
        return cached
    if len(_PUDDLE_CACHE) > 96:
        _PUDDLE_CACHE.clear()
    pad = 14
    sf = pygame.Surface((rx * 2 + pad * 2, ry * 2 + pad * 2), pygame.SRCALPHA)
    cx = rx + pad
    cy = ry + pad

    palette = {
        "lemon": ((212, 182, 24, 140), (248, 228, 72, 185), (255, 248, 162, 155)),
        "lemonade": ((230, 150, 28, 130), (255, 214, 78, 175), (255, 246, 170, 145)),
        "snow": ((164, 198, 226, 200), (232, 243, 252, 235), (255, 255, 255, 245)),
        "tomato_stain": ((156, 20, 26, 180), (214, 42, 46, 220), (255, 118, 108, 150)),
    }
    rim_c, fill_c, hi_c = palette.get(kind, palette["lemon"])

    # Неровный органический контур по гармоникам:
    n = 28
    p1 = variant * 1.37
    p2 = variant * 2.13 + 0.8
    outer_pts = []
    inner_pts = []
    for i in range(n):
        a = i * math.tau / n
        wob = 0.89 + 0.08 * math.sin(a * 3.0 + p1) + 0.05 * math.cos(a * 5.0 + p2)
        outer_pts.append((cx + math.cos(a) * rx * wob, cy + math.sin(a) * ry * wob))
        inner_pts.append((cx + math.cos(a) * rx * wob * 0.78, cy + math.sin(a) * ry * wob * 0.78))

    pygame.draw.polygon(sf, rim_c, outer_pts)
    pygame.draw.polygon(sf, fill_c, inner_pts)
    # Контур-кромка пожирнее:
    pygame.draw.polygon(sf, (*rim_c[:3], 215), outer_pts, width=2)

    # Блик-дуга с левой-верхней стороны (мокрая глянцевая поверхность):
    sheen_rect = pygame.Rect(int(cx - rx * 0.56), int(cy - ry * 0.56), max(8, int(rx * 0.82)), max(6, int(ry * 0.56)))
    pygame.draw.ellipse(sf, hi_c, sheen_rect, width=0)
    # Снег плотный: полупрозрачная середина блика открыла бы траву под сугробом.
    pygame.draw.ellipse(sf, (*fill_c[:3], fill_c[3] if kind == "snow" else 150), sheen_rect.move(int(rx * 0.06), int(ry * 0.12)))

    # Разбросанные капли-сателлиты вокруг края:
    for k in range(5):
        da = variant * 0.9 + k * (math.tau / 5.0) + 0.35
        drx = rx * (0.98 + 0.10 * ((k + variant) % 2))
        dry = ry * (0.96 + 0.10 * ((k + 1) % 2))
        bx = int(cx + math.cos(da) * drx)
        by = int(cy + math.sin(da) * dry)
        br = max(3, int(rx * (0.06 + 0.025 * (k % 3))))
        pygame.draw.ellipse(sf, (*fill_c[:3], 210), (bx - br, by - int(br * 0.7), br * 2, max(4, int(br * 1.4))))
    _PUDDLE_CACHE[key] = sf
    return sf


def draw_ellipse_reticle(
    surf: pygame.Surface,
    sx: int,
    sy: int,
    rx: int,
    ry: int,
    color: tuple[int, int, int],
    *,
    border_color: tuple[int, int, int] = (255, 225, 130),
    fill_alpha: int = 72,
    progress: float = 0.0,
    cross_mode: str = "plus",
    blink: bool = False,
) -> None:
    """Честный эллиптический телеграф: перекрестие строго внутри зоны поражения."""
    rx = max(6, int(rx))
    ry = max(4, int(ry))
    pad = 8
    sf = pygame.Surface((rx * 2 + pad * 2, ry * 2 + pad * 2), pygame.SRCALPHA)
    cx, cy = rx + pad, ry + pad
    rect = pygame.Rect(pad, pad, rx * 2, ry * 2)
    pygame.draw.ellipse(sf, (*color, fill_alpha), rect)

    prg = max(0.0, min(1.0, progress))
    if prg > 0.03:
        irx = max(3, int(round(rx * prg)))
        iry = max(2, int(round(ry * prg)))
        irect = pygame.Rect(cx - irx, cy - iry, irx * 2, iry * 2)
        pygame.draw.ellipse(sf, (*color, int(fill_alpha + 70 * prg)), irect)
        pygame.draw.ellipse(sf, (*border_color, 210), irect, width=2)

    bc = (255, 250, 225, 250) if blink else (*border_color, 235)
    pygame.draw.ellipse(sf, bc, rect, width=3)

    # Прицельные риски СТРОГО внутри эллипса:
    if cross_mode == "x":
        dx = int(rx * 0.62)
        dy = int(ry * 0.62)
        pygame.draw.line(sf, bc, (cx - dx, cy - dy), (cx + dx, cy + dy), 3)
        pygame.draw.line(sf, bc, (cx - dx, cy + dy), (cx + dx, cy - dy), 3)
    elif cross_mode == "plus":
        pygame.draw.line(sf, bc, (cx - int(rx * 0.78), cy), (cx - int(rx * 0.25), cy), 2)
        pygame.draw.line(sf, bc, (cx + int(rx * 0.25), cy), (cx + int(rx * 0.78), cy), 2)
        pygame.draw.line(sf, bc, (cx, cy - int(ry * 0.78)), (cx, cy - int(ry * 0.25)), 2)
        pygame.draw.line(sf, bc, (cx, cy + int(ry * 0.25)), (cx, cy + int(ry * 0.78)), 2)
    pygame.draw.circle(sf, bc, (cx, cy), 4)
    surf.blit(sf, (sx - cx, sy - cy))


def draw_energy_beam(
    surf: pygame.Surface,
    x1: float,
    y1: float,
    ang: float,
    half_w: float,
    color: tuple[int, int, int],
    time_s: float,
    *,
    length: float = 2400.0,
) -> None:
    """Многослойный живой лазер с бегущими волнами энергии и дульной вспышкой."""
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    ex, ey = x1 + dx * length, y1 + dy * length
    pulse = 1.0 + 0.08 * math.sin(time_s * 34.0)
    w_outer = max(12, int(round(half_w * 2.6 * pulse)))
    w_mid = max(8, int(round(half_w * 1.65)))

    # Трёхслойная основа (мягкая тень-свечение + цветной корпус + яркое белое ядро):
    pygame.draw.line(surf, _mix_c(color, (16, 8, 28), 0.45), (x1, y1), (ex, ey), w_outer)
    pygame.draw.line(surf, color, (x1, y1), (ex, ey), w_mid)

    # Две бегущие синусоидальные энергетические нити вдоль видимого участка луча (0..1450 px):
    hi_col = _mix_c(color, (255, 255, 255), 0.65)
    amp = max(4.0, half_w * 0.78)
    steps = 44
    vis_len = min(length, 1450.0)
    for sign in (-1.0, 1.0):
        pts = []
        for i in range(steps + 1):
            u = i / float(steps)
            dist = u * vis_len
            env = min(1.0, dist / 60.0)
            off = sign * math.sin(dist * 0.042 - time_s * 24.0) * amp * env
            pts.append((x1 + dx * dist + nx * off, y1 + dy * dist + ny * off))
        pygame.draw.lines(surf, hi_col, False, pts, width=3)

    # Яркое белое ядро и дульная звезда-вспышка в точке выхода:
    pygame.draw.line(surf, (255, 252, 255), (x1, y1), (ex, ey), max(5, int(round(half_w * 0.46))))
    draw_spark_star(surf, int(x1), int(y1), half_w * (1.25 + 0.18 * math.sin(time_s * 38.0)), hi_col)
    pygame.draw.circle(surf, (255, 255, 255), (int(x1), int(y1)), max(6, int(half_w * 0.55)))
