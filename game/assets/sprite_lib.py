# -*- coding: utf-8 -*-
"""Загрузчик всех спрайтов игры (только готовые PNG — никаких PIL/cv2/масок в рантайме!).

Создавать `AssetLibrary.load_all()` ТОЛЬКО после `pygame.display.set_mode(...)`
(нужен режим поверхности для `convert()` / `convert_alpha()`).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pygame

from game.core.config import asset
from game.core.input_state import SCANCODE_LABELS, binding_icon_info
from game.core.pixel_font import load_font
from game.core.utils import draw_text

# 46 заведомо пустых слотов в паке из 220 курсоров (слоты 168 — меч, НЕ пустой!)
EMPTY_CURSOR_INDICES = frozenset({
    59, 79, 99, 100, 101, 102, 103, 104, 105, 112, 113, 114, 115, 116, 117,
    118, 119, 125, 144, 145, 169, 170, 171, 172, 173, 174, 187, 188, 197, 207,
    208, 213, 214, 215, 216, 217, 218, 219,
})
EMPTY_CURSOR_INDICES = frozenset(sorted(EMPTY_CURSOR_INDICES))

VALID_EMOTE_NAMES: list[str] = []

# Чистые СТИКЕРЫ Сергея БЕЗ рамки карточки (только эти используются для его бегающего тела на траве!)
SERGEY_BODY_STICKERS = [
    "areyouserious", "burgers", "lasers", "lasers2", "nerd", "ohhiunderstanditnow",
    "scaryface", "shocked", "sybau-shutyourbitchassup", "tryingnottolaugh", "withisraelflagsonbg",
]
SERGEY_ALL_17_STEMS = [
    "areyouserious", "burgers", "burgers2", "chill2", "lasers", "lasers2", "lasers3",
    "nerd", "ohhiunderstanditnow", "scaryface", "selfie", "shocked",
    "sybau-shutyourbitchassup", "tryingnottolaugh", "turn-right", "withisraelflagsonbg", "withlemon",
]

# Точные пиксели центров глаз на исходных `_cut.png` (проверены визуально на лупе ×5 с сеткой!):
# - lasers_cut.png (172x348): левый светящийся глаз (69.0, 69.5), правый (96.0, 69.5);
# - lasers2_cut.png (192x348): левый глаз в розовой линзе (78.0, 65.0), правый (100.0, 65.0).
LASER_EYE_SRC_PX: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    "lasers": ((80.0, 72.0), (99.5, 72.0)),
    "lasers2": ((85.0, 64.5), (107.5, 64.5)),
    # lasers3_cut.png (259x292, карточка «67 OKAK»): центры глаз за очками Сергея.
    "lasers3": ((108.0, 148.0), (152.0, 148.0)),
}


def _safe_load(path: Path, alpha: bool = True) -> pygame.Surface:
    if path.exists():
        s = pygame.image.load(str(path))
        return s.convert_alpha() if alpha else s.convert()
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    surf.fill((255, 70, 120, 255))
    pygame.draw.line(surf, (20, 20, 30), (0, 0), (31, 31), 2)
    pygame.draw.line(surf, (20, 20, 30), (31, 0), (0, 31), 2)
    return surf


def scale_smooth(surf: pygame.Surface, w: int, h: int) -> pygame.Surface:
    return pygame.transform.smoothscale(surf, (max(1, int(round(w))), max(1, int(round(h)))))


def scale_nearest(surf: pygame.Surface, scale_or_size) -> pygame.Surface:
    if isinstance(scale_or_size, tuple):
        size = (max(1, int(round(scale_or_size[0]))), max(1, int(round(scale_or_size[1]))))
    else:
        size = (max(1, int(round(surf.get_width() * scale_or_size))), max(1, int(round(surf.get_height() * scale_or_size))))
    return pygame.transform.scale(surf, size)


def ensure_srcalpha(surf: pygame.Surface) -> pygame.Surface:
    """Гарантирует попиксельную альфу: поверхность без SRCALPHA — это непрозрачный
    ЧЁРНЫЙ прямоугольник, и любые повороты/масштабы из неё утащат чёрный фон за собой.

    Если альфа уже есть — возвращает как есть (без копии). Иначе пересоздаёт на SRCALPHA.
    Внимание: если альфа была потеряна РАНЬШЕ (convert()/не-SRCALPHA промежуточная),
    чёрные пиксели уже непрозрачны и этот хелпер их не воскресит — он чинит цепочку дальше.
    """
    if surf.get_flags() & pygame.SRCALPHA:
        return surf
    out = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    out.blit(surf, (0, 0))
    return out


def make_heart_surface(size: int = 28, color=(255, 92, 148), rim=(255, 236, 246)) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    u = size / 24.0
    # Две половинки и остриё сердечка — пиксельно-гладкое и яркое!
    pygame.draw.circle(s, color, (int(8.5 * u), int(8.5 * u)), int(5.5 * u))
    pygame.draw.circle(s, color, (int(15.5 * u), int(8.5 * u)), int(5.5 * u))
    pygame.draw.polygon(s, color, [
        (int(3.2 * u), int(10.5 * u)), (int(20.8 * u), int(10.5 * u)), (int(12.0 * u), int(22.0 * u)),
    ])
    # Внутренняя часть без чёрного шва
    pygame.draw.circle(s, color, (int(8.5 * u), int(9.5 * u)), int(4.5 * u))
    pygame.draw.circle(s, color, (int(15.5 * u), int(9.5 * u)), int(4.5 * u))
    pygame.draw.circle(s, rim, (int(7.5 * u), int(7.5 * u)), max(1, int(1.8 * u)))
    return s


def make_mana_orb(size: int = 22) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    r = int(size * 0.45)
    for rr, col in ((r + 2, (65, 140, 255, 55)), (r, (68, 175, 255, 235)), (max(2, r - 3), (130, 225, 255, 255))):
        pygame.draw.circle(s, col, (c, c), rr)
    pygame.draw.circle(s, (255, 255, 255, 255), (c - r // 4, c - r // 4), max(2, r // 4))
    return s


def make_tomato_surface(size: int = 30) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    u = size / 30.0
    cx, cy, r = int(15 * u), int(17 * u), int(11 * u)
    pygame.draw.circle(s, (186, 32, 40), (cx, cy), r)
    pygame.draw.circle(s, (232, 52, 48), (cx, cy - int(1 * u)), int(r * 0.86))
    pygame.draw.circle(s, (255, 130, 118), (cx - int(4 * u), cy - int(4 * u)), max(2, int(2.5 * u)))
    # Зелёная чашелистная звёздочка сверху
    for k in range(5):
        a = -math.pi / 2 + k * (math.tau / 5)
        x2, y2 = cx + math.cos(a) * r * 0.62, cy - r * 0.72 + math.sin(a) * r * 0.45
        pygame.draw.line(s, (48, 138, 50), (cx, cy - int(r * 0.8)), (int(x2), int(y2)), max(2, int(2 * u)))
    pygame.draw.line(s, (38, 108, 42), (cx, cy - r), (cx, cy - r - int(3 * u)), max(2, int(2 * u)))
    return s



def make_burger_surface(w: int = 44, h: int = 34) -> pygame.Surface:
    """Пиксельный бургер на чистой альфе (булочка с кунжутом, салат, сыр, котлета)."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (22, 48, 24, 85), (2, h - 7, w - 4, 6))
    # Нижняя булка
    pygame.draw.ellipse(s, (196, 128, 54), (3, h - 13, w - 6, 11))
    # Котлета
    pygame.draw.rect(s, (92, 48, 30), (2, h - 17, w - 4, 8), border_radius=3)
    # Сыр
    pygame.draw.polygon(s, (255, 204, 48), [(4, h - 18), (w - 5, h - 18), (w - 13, h - 11), (w - 20, h - 16), (10, h - 12)])
    # Салат
    for i in range(7):
        pygame.draw.circle(s, (96, 196, 64), (6 + i * (w - 12) // 6, h - 19), 5)
    # Верхняя булка куполом
    pygame.draw.ellipse(s, (226, 156, 72), (3, 3, w - 6, int(h * 0.62)))
    pygame.draw.ellipse(s, (246, 182, 98), (6, 4, w - 14, int(h * 0.44)))
    # Кунжут
    for sx, sy in ((w//2 - 6, 9), (w//2 + 3, 8), (w//2 - 1, 13), (w//2 + 8, 12), (w//2 - 11, 12)):
        s.set_at((int(sx), int(sy)), (255, 240, 196))
        if sx + 1 < w - 4:
            s.set_at((int(sx + 1), int(sy)), (255, 240, 196))
    return s


def make_bomb_surface(w: int = 28, h: int = 34) -> pygame.Surface:
    """Круглая осколочная бомба на чистой альфе (корпус, блик, взрыватель, искра)."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    r = min(w - 4, h - 8) // 2
    cx, cy = w // 2, h - r - 2
    pygame.draw.circle(s, (32, 38, 52), (cx, cy), r + 2)
    pygame.draw.circle(s, (64, 74, 96), (cx, cy), r)
    pygame.draw.circle(s, (104, 118, 144), (cx - r // 3, cy - r // 3), max(2, r // 3))
    # Хвостовые плоскости сверху
    pygame.draw.polygon(s, (92, 98, 118), [(cx - 7, 8), (cx + 7, 8), (cx + 5, cy - r + 2), (cx - 5, cy - r + 2)])
    pygame.draw.rect(s, (196, 52, 56), (cx - 5, cy - r - 2, 10, 4))
    return s


def make_rocket_surface(w: int = 24, h: int = 62) -> pygame.Surface:
    """Пиксельная ракета носом ВВЕРХ на чистой альфе (поворот через rotate_ship_up)."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cx = w // 2
    # Сопло и пламя снизу
    pygame.draw.polygon(s, (255, 150, 30), [(cx - 5, h - 14), (cx + 5, h - 14), (cx, h - 1)])
    pygame.draw.polygon(s, (255, 236, 110), [(cx - 3, h - 14), (cx + 3, h - 14), (cx, h - 6)])
    pygame.draw.rect(s, (72, 76, 94), (cx - 4, h - 18, 8, 6))
    # Крылья
    pygame.draw.polygon(s, (208, 52, 62), [(cx - 11, h - 16), (cx - 4, h - 30), (cx - 4, h - 14)])
    pygame.draw.polygon(s, (208, 52, 62), [(cx + 11, h - 16), (cx + 4, h - 30), (cx + 4, h - 14)])
    # Тело
    pygame.draw.rect(s, (232, 236, 248), (cx - 6, 14, 12, h - 30), border_radius=3)
    pygame.draw.rect(s, (178, 186, 206), (cx + 2, 15, 4, h - 32))
    pygame.draw.polygon(s, (222, 54, 68), [(cx, 1), (cx + 6, 16), (cx - 6, 16)])
    pygame.draw.rect(s, (222, 54, 68), (cx - 6, h - 26, 12, 4))
    pygame.draw.circle(s, (80, 160, 230), (cx, h // 2 - 2), 3)
    return s


def rotate_ship_up(surface: pygame.Surface, angle_rad: float) -> pygame.Surface:
    """Поворачивает спрайт, чей нос изначально смотрит ВВЕРХ, так чтобы нос смотрел по вектору угла angle_rad
    (где angle_rad = atan2(dy, dx): 0 = вправо, pi/2 = вниз, -pi/2 = вверх)."""
    return pygame.transform.rotate(surface, -math.degrees(angle_rad) - 90.0)


def make_tree_surface(w: int = 88, h: int = 132) -> pygame.Surface:
    """Полноценное круглое дерево: ствол с корнями и многоярусная крона с верхушкой.

    Раньше здесь был квадратный тайл 76×76, из-за чего деревья выглядели как
    приплюснутый кружок без верхушки. Рисуем процедурно в пиксельном стиле пака.
    """
    import random as _random
    rng = _random.Random(4242)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cx = w // 2
    # Мягкая тень на земле:
    pygame.draw.ellipse(s, (20, 45, 24, 80), (cx - 26, h - 12, 52, 12))
    # Ствол: сужается кверху, светлая кора слева, тёмные прожилки:
    trunk = [(cx - 8, h - 2), (cx + 8, h - 2), (cx + 5, h - 52), (cx - 5, h - 52)]
    pygame.draw.polygon(s, (122, 82, 48), trunk)
    pygame.draw.polygon(s, (74, 48, 28), trunk, width=2)
    pygame.draw.line(s, (168, 118, 70), (cx - 4, h - 6), (cx - 3, h - 48), 3)
    pygame.draw.line(s, (92, 60, 36), (cx + 3, h - 8), (cx + 2, h - 44), 2)
    # Корни:
    pygame.draw.polygon(s, (122, 82, 48), [(cx - 7, h - 4), (cx - 20, h - 1), (cx - 6, h - 12)])
    pygame.draw.polygon(s, (122, 82, 48), [(cx + 7, h - 4), (cx + 20, h - 1), (cx + 6, h - 12)])
    # Крона ярусами снизу вверх (каждый комок: тёмный контур → база → свет → блик):
    blobs = ((cx - 24, 74, 21), (cx + 24, 74, 21), (cx, 62, 32), (cx, 38, 23), (cx, 18, 12))
    for (bx, by, br) in blobs:
        pygame.draw.circle(s, (34, 64, 32), (bx, by), br + 3)
    for (bx, by, br) in blobs:
        pygame.draw.circle(s, (56, 108, 44), (bx, by), br)
        pygame.draw.circle(s, (84, 146, 60), (bx - br // 4, by - br // 4), max(5, int(br * 0.68)))
        pygame.draw.circle(s, (122, 182, 86), (bx - br // 3, by - br // 3), max(3, int(br * 0.38)))
    # Пиксельные вкрапления листвы (детерминированно):
    for _ in range(30):
        bx, by, br = blobs[rng.randrange(len(blobs))]
        px_ = bx + rng.randint(-br, br)
        py_ = by + rng.randint(-br, br)
        if math.hypot(px_ - bx, py_ - by) <= br:
            col = rng.choice(((44, 92, 38), (150, 204, 102), (70, 130, 52)))
            pygame.draw.rect(s, col, (px_, py_, 3, 3))
    # Несколько яблок:
    for (ax, ay) in ((cx - 26, 82), (cx + 20, 90), (cx - 8, 48), (cx + 30, 62), (cx + 6, 34)):
        pygame.draw.circle(s, (96, 30, 30), (ax, ay), 4)
        pygame.draw.circle(s, (214, 64, 64), (ax, ay - 1), 3)
    # Росток на самой верхушке:
    pygame.draw.line(s, (74, 48, 28), (cx, 10), (cx + 2, 2), 2)
    pygame.draw.ellipse(s, (122, 182, 86), (cx - 8, 0, 9, 6))
    pygame.draw.ellipse(s, (96, 160, 68), (cx + 2, 0, 9, 6))
    return s



def make_pine_surface(w: int = 76, h: int = 140) -> pygame.Surface:
    """Ёлка/сосна: ярусные треугольники кроны с тёмной окантовкой и острой верхушкой."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cx = w // 2
    pygame.draw.ellipse(s, (20, 45, 24, 80), (cx - 24, h - 12, 48, 12))
    # Ствол:
    pygame.draw.rect(s, (110, 74, 44), (cx - 5, h - 30, 10, 28))
    pygame.draw.rect(s, (74, 48, 28), (cx - 5, h - 30, 10, 28), width=2)
    pygame.draw.line(s, (150, 104, 60), (cx - 2, h - 26), (cx - 2, h - 6), 2)
    # Ярусы снизу вверх: сначала тёмная окантовка шире, потом зелень:
    tiers = ((h - 22, 36, h - 78), (h - 44, 29, h - 102), (h - 66, 21, h - 122), (h - 86, 13, 3))
    for (base_y, half_w, top_y) in tiers:
        pygame.draw.polygon(s, (30, 58, 30), [(cx - half_w - 3, base_y + 3), (cx + half_w + 3, base_y + 3), (cx, top_y - 3)])
    for (base_y, half_w, top_y) in tiers:
        pygame.draw.polygon(s, (52, 104, 44), [(cx - half_w, base_y), (cx + half_w, base_y), (cx, top_y)])
        pygame.draw.polygon(s, (82, 142, 60), [(cx - int(half_w * 0.62), base_y - 3), (cx + int(half_w * 0.3), base_y - 3), (cx, top_y + (base_y - top_y) // 3)])
    # Снежно-светлые искры хвои по ярусам:
    for (ix, iy) in ((cx - 18, h - 44), (cx + 14, h - 58), (cx - 10, h - 76), (cx + 10, h - 92), (cx - 4, h - 108), (cx + 16, h - 36)):
        pygame.draw.circle(s, (168, 220, 122), (ix, iy), 3)
    return s


def make_bush_surface(w: int = 92, h: int = 54, seed: int = 7, variant: int = 0) -> pygame.Surface:
    """Процедурный куст вместо квадратного тайла: комки листвы с тёмной окантовкой,
    бликами, ягодами/цветами — по вариантам (0: красные ягоды, 1: розовые цветы, 2: светлый с жёлтыми).

    Полотно шире комков с запасом: раньше внешние комки с тёмной окантовкой
    срезались краем поверхности («обрубленные» бока куста) — теперь помещаются целиком."""
    import random as _random
    rng = _random.Random(seed * 131 + variant * 17 + 5)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, base_y = w // 2, h - 4
    # Мягкая тень:
    pygame.draw.ellipse(s, (20, 45, 24, 70), (cx - 28, h - 10, 56, 10))
    # Комки кроны куста (низкий широкий силуэт):
    blobs = ((cx - 22, h - 22, 17), (cx + 22, h - 22, 17), (cx - 6, h - 32, 20), (cx + 12, h - 34, 15), (cx, h - 18, 18))
    dark, mid, light, hi = ((30, 58, 30), (48, 98, 40), (76, 134, 54), (118, 176, 80)) if variant != 2 else \
        ((44, 76, 36), (76, 128, 54), (116, 172, 78), (168, 216, 116))
    for (bx, by, br) in blobs:
        pygame.draw.circle(s, dark, (bx, by), br + 3)
    for (bx, by, br) in blobs:
        pygame.draw.circle(s, mid, (bx, by), br)
        pygame.draw.circle(s, light, (bx - br // 4, by - br // 4), max(5, int(br * 0.66)))
        pygame.draw.circle(s, hi, (bx - br // 3, by - br // 3), max(3, int(br * 0.36)))
    # Пиксельная фактура листвы:
    for _ in range(26):
        bx, by, br = blobs[rng.randrange(len(blobs))]
        px_, py_ = bx + rng.randint(-br, br), by + rng.randint(-br, br)
        if math.hypot(px_ - bx, py_ - by) <= br:
            pygame.draw.rect(s, rng.choice((dark, hi, light)), (px_, py_, 3, 3))
    # Ягоды / цветы по варианту:
    deco = ((214, 64, 64), (255, 168, 212), (255, 214, 80))[variant % 3]
    deco_dark = ((150, 36, 44), (214, 96, 168), (232, 168, 40))[variant % 3]
    for _ in range(11):
        bx, by, br = blobs[rng.randrange(len(blobs))]
        px_, py_ = bx + rng.randint(-br + 3, br - 3), by + rng.randint(-br + 2, br - 2)
        if math.hypot(px_ - bx, py_ - by) <= br - 2:
            pygame.draw.circle(s, deco_dark, (px_, py_), 4)
            pygame.draw.circle(s, deco, (px_, py_ - 1), 3)
    return s


def make_israel_flag_surface(w: int = 110, h: int = 80) -> pygame.Surface:
    """Настоящий флаг Израиля (предрендер 1 раз, дальше только блит):
    белое полотнище, две синие полосы с отступами сверху и снизу и звезда Давида
    (два наложенных треугольника) строго по центру."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    blue = (27, 94, 190)
    pygame.draw.rect(s, (250, 252, 255), (0, 0, w, h), border_radius=max(2, w // 24))
    stripe_h = max(3, int(round(h * 0.145)))
    inset = max(2, int(round(h * 0.135)))
    pygame.draw.rect(s, blue, (0, inset, w, stripe_h))
    pygame.draw.rect(s, blue, (0, h - inset - stripe_h, w, stripe_h))
    cx, cy = w / 2.0, h / 2.0
    r_out = h * 0.24
    lw = max(2, int(round(h * 0.038)))
    def _tri(rot_deg: float):
        pts = []
        for k in range(3):
            ang = math.radians(rot_deg + 120.0 * k)
            pts.append((cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)))
        return pts
    pygame.draw.lines(s, blue, True, _tri(-90.0), lw)    # треугольник вершиной вверх
    pygame.draw.lines(s, blue, True, _tri(90.0), lw)     # треугольник вершиной вниз = звезда Давида
    # Тонкая рамка полотнища, чтобы флаг читался на светлой траве/небе:
    pygame.draw.rect(s, (120, 140, 170), (0, 0, w, h), width=max(1, lw // 2), border_radius=max(2, w // 24))
    return s


def make_cork_surface(w: int = 130, h: int = 90) -> pygame.Surface:
    """Предрендеренная пробка: дубовая пробка + золотая фольга.
    Для «Салюта пробок» спрайт 130×90 — ровно в 5 раз крупнее прежних 26×18."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    # Пропорции исходного спрайта 26×18: (2,4,18,10) для дерева и (17,2,8,14) для фольги.
    body = pygame.Rect(int(w * 2 / 26), int(h * 4 / 18), int(w * 18 / 26), int(h * 10 / 18))
    foil = pygame.Rect(int(w * 17 / 26), int(h * 2 / 18), int(w * 8 / 26), int(h * 14 / 18))
    bw = max(1, int(h * 0.055))
    pygame.draw.rect(s, (232, 196, 130), body, border_radius=int(h * 0.16))
    # Фактура пробкового дерева: тёмные крапинки по телу:
    import random as _random
    rng = _random.Random(99)
    for _ in range(max(4, w // 14)):
        px_, py_ = rng.randint(body.x + 3, body.right - 3), rng.randint(body.y + 3, body.bottom - 3)
        pygame.draw.circle(s, (196, 158, 96), (px_, py_), max(1, int(h * 0.035)))
    pygame.draw.rect(s, (246, 210, 80), foil, border_radius=int(h * 0.14))
    # Полосы фольги:
    for k in range(1, 4):
        fx = foil.x + foil.w * k // 4
        pygame.draw.line(s, (196, 160, 40), (fx, foil.y + 3), (fx, foil.bottom - 3), max(1, bw // 2))
    pygame.draw.rect(s, (150, 104, 52), body, width=bw, border_radius=int(h * 0.16))
    pygame.draw.rect(s, (160, 124, 36), foil, width=bw, border_radius=int(h * 0.14))
    # Блик сверху:
    pygame.draw.line(s, (255, 236, 180), (body.x + int(w * 0.08), body.y + int(h * 0.07)),
                     (body.x + int(w * 0.4), body.y + int(h * 0.07)), max(2, int(h * 0.06)))
    return s


def make_crate_surface(w: int = 42, h: int = 44) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    body = pygame.Rect(2, 6, w - 4, h - 10)
    # Мягкая тень на земле (эллипс на альфе — без квадратов!)
    shadow = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (20, 45, 24, 90), (1, h - 12, w - 2, 12))
    s.blit(shadow, (0, 0))
    pygame.draw.rect(s, (198, 142, 78), body, border_radius=4)
    # Светлые доски сверху
    pygame.draw.rect(s, (232, 182, 112), (body.x + 3, body.y + 3, body.w - 6, body.h - 6), border_radius=3)
    # Рамка ящика
    pygame.draw.rect(s, (138, 86, 44), body, width=3, border_radius=4)
    # Диагональный крест внутри ящика
    pygame.draw.line(s, (146, 94, 48), (body.x + 6, body.y + 6), (body.right - 6, body.bottom - 6), 5)
    pygame.draw.line(s, (180, 122, 62), (body.x + 6, body.y + 6), (body.right - 6, body.bottom - 6), 2)
    pygame.draw.line(s, (146, 94, 48), (body.right - 6, body.y + 6), (body.x + 6, body.bottom - 6), 5)
    pygame.draw.line(s, (180, 122, 62), (body.right - 6, body.y + 6), (body.x + 6, body.bottom - 6), 2)
    # Маленькие гвоздики
    for gx, gy in ((body.x + 4, body.y + 4), (body.right - 5, body.y + 4), (body.x + 4, body.bottom - 5), (body.right - 5, body.bottom - 5)):
        s.set_at((gx, gy), (72, 48, 32))
    return s


def make_barrel_surface(w: int = 34, h: int = 44) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (20, 45, 24, 90), (0, h - 10, w, 10))
    body = pygame.Rect(3, 4, w - 6, h - 8)
    pygame.draw.ellipse(s, (192, 130, 66), (body.x, body.y, body.w, body.h))
    pygame.draw.rect(s, (206, 144, 76), (body.x + 3, body.centery - body.h // 3, body.w - 6, (body.h * 2) // 3))
    # Вертикальные клёпки бочки
    for i in range(5):
        xx = body.x + 6 + i * ((body.w - 12) // 4)
        pygame.draw.line(s, (162, 102, 48), (xx, body.y + 5), (xx, body.bottom - 5), 1)
    # Обручи
    for yy in (body.y + int(body.h * 0.26), body.y + int(body.h * 0.70)):
        pygame.draw.line(s, (78, 82, 98), (body.x + 1, yy), (body.right - 2, yy), 3)
        pygame.draw.line(s, (126, 134, 154), (body.x + 3, yy - 1), (body.right - 4, yy - 1), 1)
    # Крышка сверху
    pygame.draw.ellipse(s, (162, 110, 56), (body.x + 4, body.y, body.w - 8, 9))
    pygame.draw.ellipse(s, (226, 172, 106), (body.x + 6, body.y + 1, body.w - 12, 6))
    return s



class SpriteSheetAnimation:
    """Покадровый клип с разной длительностью кадров."""

    def __init__(self, frames: list[pygame.Surface], durations_ms: list[int]):
        self.frames = frames
        self.durations = [max(0.016, float(d) / 1000.0) for d in durations_ms] or [0.1]
        self.total_time = sum(self.durations) or 0.1
        self.prefix: list[float] = []
        acc = 0.0
        for d in self.durations:
            self.prefix.append(acc)
            acc += d

    def frame_at(self, t: float) -> pygame.Surface:
        t = t % self.total_time
        for i, start in enumerate(self.prefix):
            if t < start + self.durations[i]:
                return self.frames[min(len(self.frames) - 1, i)]
        return self.frames[-1]

    def frame_index_at(self, t: float) -> int:
        t = t % self.total_time
        for i, start in enumerate(self.prefix):
            if t < start + self.durations[i]:
                return min(len(self.frames) - 1, i)
        return len(self.frames) - 1


class AssetLibrary:
    BOB_FRAME_H = 56     # высота кадра Боба (кроп без верхних полей); тело ~50–52 px
    FEM_FRAME_W = 78     # размеры кадра фембоя (высота 142 px — тело ~128 px: в ~2.5 раза выше Боба!)
    FEM_FRAME_H = 142
    SERGEY_BATTLE_H = 152  # видимая высота стикера Сергея на траве (по alpha bbox!)

    def __init__(self) -> None:
        self.bob_idle: dict[str, pygame.Surface] = {}
        self.bob_run: dict[str, list[pygame.Surface]] = {}
        self.bob_idle_anim: dict[str, list[pygame.Surface]] = {}
        self.bob_phone: list[pygame.Surface] = []
        self.bob_sit: list[pygame.Surface] = []
        self._bob_cache: dict[tuple[int, str, int], pygame.Surface] = {}

        self.fem_idle: dict[str, list[pygame.Surface]] = {}
        self.fem_run: dict[str, list[pygame.Surface]] = {}
        self.fem_all_frames: list[pygame.Surface] = []
        self.bob_corpse_frames: list[pygame.Surface] = []

        self.sergey: dict[str, pygame.Surface] = {}       # боевые силуэты ~152px высотой (для стикеров) или карточки по запросу
        self.sergey_big: dict[str, pygame.Surface] = {}   # крупные целые стикеры для диалогов/меню/смерти (~310px)
        self.sergey_card: dict[str, pygame.Surface] = {}  # 17 чистых карточек для галереи 17 фото (~300px)
        self.sergey_orig_size: dict[str, tuple[int, int]] = {}
        self.sergey_orig_bb: dict[str, pygame.Rect] = {}
        self.eye_rel_in_img: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {}

        self.anya_cut: pygame.Surface | None = None
        self.anya_card: pygame.Surface | None = None
        self.anya_portrait: pygame.Surface | None = None
        self.anya_battle: pygame.Surface | None = None
        self.extra_photo: pygame.Surface | None = None
        self.anya_photo_real: pygame.Surface | None = None

        self.famsul_idle: SpriteSheetAnimation | None = None
        self.famsul_idle_preview: pygame.Surface | None = None
        self.famsul_head: SpriteSheetAnimation | None = None
        self.famsul_cards: dict[int, SpriteSheetAnimation] = {}
        self.vlad_card: pygame.Surface | None = None
        self.vlad_sticker: pygame.Surface | None = None

        self.emotes: dict[str, pygame.Surface] = {}
        self.emote_names: list[str] = []
        self.emote_scaled2: dict[str, pygame.Surface] = {}
        self.emote_scaled3: dict[str, pygame.Surface] = {}

        self.cursors_raw: dict[int, pygame.Surface] = {}
        self.cursors_big: dict[tuple[int, int], pygame.Surface] = {}

        self.grass_base: pygame.Surface | None = None
        self.grass_chunks: list[pygame.Surface] = []
        self.stone_tile: pygame.Surface | None = None
        self.crate_surf: pygame.Surface | None = None
        self.barrel_surf: pygame.Surface | None = None
        self.tree_surf: pygame.Surface | None = None
        self.tree_pine_surf: pygame.Surface | None = None
        self.bush_surf: pygame.Surface | None = None
        self.bush_surfs: list[pygame.Surface] = []
        self.flag_surf: pygame.Surface | None = None  # готовый флаг Израиля для атаки (предрендер)
        self.cork_surf: pygame.Surface | None = None        # обычная пробка 26×18
        self.cork_giant_surf: pygame.Surface | None = None  # гигантская пробка «Салюта» 130×90 (×5)
        self.potion_surf: pygame.Surface | None = None
        self.health_potion_surf: pygame.Surface | None = None
        self.poison_potion_surf: pygame.Surface | None = None
        self.rainbow_potion_surf: pygame.Surface | None = None
        self.speed_potion_surf: pygame.Surface | None = None
        self.vlad_potion_surf: pygame.Surface | None = None
        self.teleport_potion_surf: pygame.Surface | None = None

        self.ships: dict[int, pygame.Surface] = {}
        self.ships_rot_cache: dict[tuple[int, int, float], pygame.Surface] = {}
        self.shmup_tiles: dict[int, pygame.Surface] = {}
        self.bomb_surf: pygame.Surface | None = None
        self.rocket_surf: pygame.Surface | None = None

        self.proj_mana = make_mana_orb(22)
        self.proj_heart = make_heart_surface(30)
        self.heart_hud = make_heart_surface(22, (240, 68, 98), (255, 230, 235))
        self.tomato_surf = make_tomato_surface(32)

        self.input_tiles: dict[int, pygame.Surface] = {}
        self.telegram_shots: list[tuple[str, pygame.Surface]] = []

    def load_all(self, progress_cb=None) -> "AssetLibrary":
        steps = [
            (0.08, "Загрузка героя…", self._load_bob),
            (0.18, "Загрузка фембой-формы…", self._load_femboy),
            (0.45, "Загрузка Сергея и друзей…", self._load_sergey_and_friends),
        ]
        for pct, label, fn in steps:
            if progress_cb:
                progress_cb(pct, label)
            fn()
        self._sergey_cut = dict(self.sergey)
        self._sergey_big_cut = dict(self.sergey_big)
        self._sergey_cut_eyes = dict(self.eye_rel_in_img)
        self._sergey_background = None
        for pct, label, fn in (
            (0.56, "Загрузка эмоций…", self._load_emotes),
            (0.64, "Загрузка курсоров…", self._load_cursors),
            (0.70, "Загрузка декора и зелий…", self._load_farm),
            (0.75, "Загрузка самолётов…", self._load_shmup),
            (0.82, "Загрузка иконок клавиш…", self._load_inputs),
            (0.88, "Загрузка скриншотов…", self._load_telegram_shots),
        ):
            if progress_cb:
                progress_cb(pct, label)
            fn()
        return self

    # ------------------------------------------------------------------
    # Димас ботяра (dimas_*.png): 16×32, тело y≈10..32, стопы на y=32
    # ------------------------------------------------------------------
    @staticmethod
    def _slice_strip(path: Path, cw: int = 16, ch: int = 32) -> list[pygame.Surface]:
        sheet = _safe_load(path, alpha=True)
        cols = max(1, sheet.get_width() // cw)
        out = []
        for i in range(cols):
            frame = pygame.Surface((cw, ch), pygame.SRCALPHA)
            frame.blit(sheet, (0, 0), pygame.Rect(i * cw, 0, cw, ch))
            out.append(frame)
        return out

    def _scale_bob_cropped(self, frame: pygame.Surface, y0: int) -> pygame.Surface:
        ch = 32 - y0
        cell = pygame.Surface((16, ch), pygame.SRCALPHA)
        cell.blit(frame, (0, -y0))
        # Пиксельный NEAREST: кадр ~ (int(16*sc), int(ch*sc)) -> высота кадра ~56px, стопы на y=32 внизу!
        sc = self.BOB_FRAME_H / float(ch)
        # ensure_srcalpha: цепочка масштабов не должна потерять альфу ни на одном шаге (чёрный фон!):
        return ensure_srcalpha(pygame.transform.scale(cell, (max(8, int(round(16 * sc))), self.BOB_FRAME_H)))

    def _load_bob(self) -> None:
        bdir = asset("dimasbotyara")
        # dimas_idle.png (4 кадра): [right, up, left, down]
        idle4 = self._slice_strip(bdir / "dimas_idle.png")
        run24 = self._slice_strip(bdir / "dimas_run.png")
        anim24 = self._slice_strip(bdir / "dimas_idle_anim.png")
        groups = {"right": (0, 6), "up": (6, 12), "left": (12, 18), "down": (18, 24)}

        # Общий верхний порог кропа для всех кадров бега/стойки — чтобы ноги не прыгали!
        min_top = 32
        for fr in (idle4 + run24):
            bb = fr.get_bounding_rect(min_alpha=15)
            if bb.height > 4:
                min_top = min(min_top, bb.top)
        # Отступ на 1 пиксель сверху макушки (но не выше 6), нижний край строго на y=32 (стопы!)
        crop_y0 = max(6, min(min_top, 14) - 1)
        # Кровавые варианты режем тем же порогом — иначе стопы/рост «прыгали» бы между кадрами.
        self._bob_crop_y0 = crop_y0

        self.bob_idle = {
            "right": self._scale_bob_cropped(idle4[0], crop_y0),
            "up": self._scale_bob_cropped(idle4[1], crop_y0),
            "left": self._scale_bob_cropped(idle4[2], crop_y0),
            "down": self._scale_bob_cropped(idle4[3], crop_y0),
        }
        self.bob_run = {}
        self.bob_idle_anim = {}
        self._bob_frames_scaled = {"run": {}, "idle_anim": {}}
        for d, (a, b) in groups.items():
            raw_run = run24[a:b]
            raw_idle = anim24[a:b]
            self._bob_frames_scaled["run"][d] = [self._scale_bob_cropped(fr, crop_y0) for fr in raw_run] or [self.bob_idle[d]]
            self._bob_frames_scaled["idle_anim"][d] = [self._scale_bob_cropped(fr, crop_y0) for fr in raw_idle] or [self.bob_idle[d]]
            # В совместимых полях bob_run / bob_idle_anim храним уже отмасштабированные кадры с правильной привязкой ног
            self.bob_run[d] = list(self._bob_frames_scaled["run"][d])
            self.bob_idle_anim[d] = list(self._bob_frames_scaled["idle_anim"][d])

        # Сырые 16x32 кадры телефона и стойки для портретов в диалогах
        self.bob_phone = self._slice_strip(bdir / "dimas_phone.png")
        self.bob_sit = self._slice_strip(bdir / "dimas_sit3.png") or list(self.bob_phone)
        self.bob_phone_portrait = self._scale_bob_cropped(self.bob_phone[min(4, len(self.bob_phone) - 1)] if self.bob_phone else idle4[3], crop_y0)
        self.bob_big_portrait = pygame.transform.scale(self.bob_idle["down"], (self.bob_idle["down"].get_width() * 2, self.bob_idle["down"].get_height() * 2))

        # Лежащий мёртвый димас на траве (на спине / на боку) — заранее повёрнутые плашмя кадры направлений!
        base_down = self.bob_idle["down"]
        flat = pygame.transform.rotate(base_down, 90)  # лежит горизонтально!
        # Смягчаем насыщенность слегка (приглушаем цвета) — готовая картинка на время 0..1 с
        self.bob_corpse_surf = scale_nearest(flat, (int(flat.get_width() * 1.05), int(flat.get_height() * 1.05)))

    # ------------------------------------------------------------------
    # Кровавые варианты димаса (assets/dimasbotyara/dimas_{idle_anim,run}_hpNN.png):
    # те же 24 кадра 16×32, но с ранами. NN — сколько ПРОЦЕНТОВ HP осталось
    # (hp90 — легко задет, hp10 — почти труп). Грузятся лениво: пока кровь выключена
    # в настройках, ни один файл не читается.
    # ------------------------------------------------------------------
    BOB_BLOOD_STEPS: tuple[int, ...] = (90, 80, 70, 60, 50, 40, 30, 20, 10)
    BOB_BLOOD_DIR_GROUPS = {"right": (0, 6), "up": (6, 12), "left": (12, 18), "down": (18, 24)}

    def bob_blood_step(self, hp_ratio: float | None) -> int | None:
        """Порог спрайта с кровью по доле оставшегося HP (None — кровь не нужна)."""
        if hp_ratio is None:
            return None
        try:
            pct = float(hp_ratio) * 100.0
        except (TypeError, ValueError):
            return None
        if pct >= 91.0:
            return None
        step = int(math.ceil(max(1.0, pct) / 10.0) * 10)
        for cand in self.BOB_BLOOD_STEPS:            # ближайший СУЩЕСТВУЮЩИЙ порог
            if step >= cand:
                return cand
        return self.BOB_BLOOD_STEPS[-1]

    def _load_bob_blood(self, kind: str, step: int) -> dict[str, list[pygame.Surface]]:
        """Кадры с кровью одного порога (`kind` = "run" | "idle"). Кэш на библиотеке."""
        cache = getattr(self, "_bob_blood_cache", None)
        if cache is None:
            cache = {}
            self._bob_blood_cache = cache
        key = (kind, int(step))
        cached = cache.get(key)
        if cached is not None:
            return cached
        prefix = "dimas_run" if kind == "run" else "dimas_idle_anim"
        y0 = int(getattr(self, "_bob_crop_y0", 8))
        path = asset("dimasbotyara") / f"{prefix}_hp{int(step)}.png"
        # Нет файла (старый набор ассетов) — молча остаёмся на обычных кадрах, без «розового креста».
        frames = self._slice_strip(path) if path.exists() else []
        out: dict[str, list[pygame.Surface]] = {}
        if frames:
            for d, (a, b) in self.BOB_BLOOD_DIR_GROUPS.items():
                out[d] = [self._scale_bob_cropped(fr, y0) for fr in frames[a:b]]
        cache[key] = out
        return out

    def bob_sprite(self, direction: str, moving: bool, t: float, femboy: bool = False,
                   blood_ratio: float | None = None) -> pygame.Surface:
        """Кадр димаса ботяры. `blood_ratio` — доля оставшегося HP (0..1) для кровавых кадров.

        Кровь включается ТОЛЬКО когда её передали (`blood_ratio`) — т.е. вызывает бой и только
        при включённой настройке `show_blood`. Без аргумента поведение прежнее.
        """
        if femboy:
            table = self.fem_run if moving else self.fem_idle
            grp = table.get(direction) or table.get("down") or []
            if grp:
                speed = 11.0 if moving else 3.4
                return grp[int(t * speed) % len(grp)]
        d = direction if direction in ("right", "up", "left", "down") else "down"
        if moving:
            frames = self._bob_frames("run", d, blood_ratio)
            return frames[int(t * 13.0) % len(frames)]
        # Спокойная анимация дыхания (берём равномерно распределённые по 6 кадрам позы кадры без прыжка)
        frames = self._bob_frames("idle", d, blood_ratio)
        if frames:
            idx = int(t * 3.0) % len(frames)
            return frames[idx]
        return self.bob_idle[d]

    def _bob_frames(self, kind: str, d: str, blood_ratio: float | None) -> list[pygame.Surface]:
        """Кадры для направления: с кровью, если она включена и файл порога есть."""
        if blood_ratio is not None:
            step = self.bob_blood_step(blood_ratio)
            if step is not None:
                grp = self._load_bob_blood(kind, step).get(d)
                if grp:
                    return grp
        if kind == "run":
            return self.bob_run.get(d) or [self.bob_idle[d]]
        return self.bob_idle_anim.get(d, [])

    # ------------------------------------------------------------------
    # Фембой: 64×128 кадры (row0=down, row1=left, row2=right, row3=up), стопы y≈114
    # ------------------------------------------------------------------
    def _load_femboy(self) -> None:
        """Фембой — огромная форма игрока (~141px видимого роста против ~46px у обычного Боба — в 2.5–2.8 раза выше!).
        В исходных листах `64X128_Idle_Free.png` / `64X128_Runing_Free.png` (8×4 ячеек 64×128, строки:
        down=0, left=1, right=2, up=3) под стопами нарисована овальная полупрозрачная тень (y≈95..116, alpha≈125),
        а сами стопы стоят на y≈105 (idle) и y≈107 (run) и имеют alpha=255!
        Убираем тень по альфе (alpha<220 в нижней зоне и всё ниже y=110), кропаем единый прямоугольник
        вокруг центра тела (cx=32) и масштабируем чётко (NEAREST), чтобы стопы стояли на `midbottom` без скачков."""
        fdir = asset("dimasbotyara", "femboy")
        row_for_dir = {"down": 0, "left": 1, "right": 2, "up": 3}
        crop_box = pygame.Rect(3, 13, 58, 96)   # x=[3..61] (симметрично вокруг 32), y=[13..109] (стопы внизу!)
        target_h = 144
        target_w = max(24, int(round(crop_box.w * target_h / crop_box.h)))

        try:
            import numpy as np
        except ImportError:
            np = None

        for target_dict, fname in ((self.fem_idle, "64X128_Idle_Free.png"), (self.fem_run, "64X128_Runing_Free.png")):
            sheet = _safe_load(fdir / fname, alpha=True)
            for dname, r in row_for_dir.items():
                frames = []
                for c in range(8):
                    rect = pygame.Rect(c * 64, r * 128, 64, 128)
                    if rect.right > sheet.get_width() or rect.bottom > sheet.get_height():
                        continue
                    cell = pygame.Surface((64, 128), pygame.SRCALPHA)
                    cell.blit(sheet, (0, 0), rect)
                    # Чистим полупрозрачную тень на земле векторизованно через NumPy (в ~10 раз быстрее циклов get_at/set_at):
                    if np is not None:
                        pa = pygame.surfarray.pixels_alpha(cell)
                        prgb = pygame.surfarray.pixels3d(cell)
                        mask = pa[:, 88:128] < 220
                        pa[:, 88:128][mask] = 0
                        prgb[:, 88:128][mask] = 0
                        del pa, prgb
                    crop = cell.subsurface(crop_box).copy()
                    scaled = ensure_srcalpha(pygame.transform.scale(crop, (target_w, target_h)))
                    frames.append(scaled)
                target_dict[dname] = frames
        self.fem_all_frames = []
        for k in ("down", "left", "right", "up"):
            self.fem_all_frames.extend(self.fem_idle.get(k, []))

    # ------------------------------------------------------------------
    # Сергей, Аня, Фам Суль, Влад, доп. фото
    # ------------------------------------------------------------------
    def _load_sergey_and_friends(self) -> None:
        pdir = asset("processed")
        proc_s = pdir / "sergey"
        self.sergey_big = {}
        for stem in SERGEY_ALL_17_STEMS:
            cut_p = proc_s / f"{stem}_cut.png"
            if cut_p.exists():
                im = pygame.image.load(str(cut_p)).convert_alpha()
                bb = im.get_bounding_rect(min_alpha=18)
                if bb.width < 5 or bb.height < 5:
                    bb = im.get_rect()
                self.sergey_orig_size[stem] = (im.get_width(), im.get_height())
                self.sergey_orig_bb[stem] = bb
                # Силуэт без прозрачных полей (для боя и стикеров)
                sil = im.subsurface(bb).copy()
                # Для широкого стикера (с монитором) слегка поменьше высотой, чтобы вписывался гармонично
                target_h = self.SERGEY_BATTLE_H if stem != "burgers" else 138
                if stem in ("chill2", "burgers2", "lasers3", "selfie", "turn-right", "withlemon"):
                    # карточные _cut — на арене не используются, но если попадут сюда, масштабируем разумно
                    target_h = 150
                sc = target_h / max(1, bb.height)
                tw = max(6, int(round(bb.width * sc)))
                battle_img = scale_smooth(sil, tw, target_h)
                self.sergey[stem] = battle_img

                # Для лазерных стикеров вычисляем положение глаз в долях внутри battle_img (по bb исходного PNG)
                if stem in LASER_EYE_SRC_PX:
                    rel_pts = []
                    for ex, ey in LASER_EYE_SRC_PX[stem]:
                        fx = (ex - bb.left) / max(1, bb.width)
                        fy = (ey - bb.top) / max(1, bb.height)
                        rel_pts.append((max(0.0, min(1.0, fx)), max(0.0, min(1.0, fy))))
                    self.eye_rel_in_img[stem] = (rel_pts[0], rel_pts[1])

                # Большая версия для диалогов/побед/меню: стикер ЦЕЛИКОМ без обрезки подбородка/лица!
                # (силуэт `sil` уже содержит весь Сергея с белой обводкой — просто вставляем его в отступы пропорции кадра)
                bh = 300
                bsc = bh / max(1, bb.height)
                bw = int(round(bb.width * bsc))
                if stem not in SERGEY_BODY_STICKERS:
                    # Для карточных стемов в больших портретах лучше не вырезку стикера (у _cut это карточка), а карточка из card!
                    pass
                self.sergey_big[stem] = scale_smooth(sil, bw, bh)

            card_p = proc_s / f"{stem}_card.png"
            if card_p.exists():
                c = pygame.image.load(str(card_p)).convert_alpha()
                ch = 300
                csc = ch / c.get_height()
                self.sergey_card[stem] = scale_smooth(c, int(round(c.get_width() * csc)), ch)
            elif stem in self.sergey:
                self.sergey_card[stem] = self.sergey[stem]

        # Если каких-то карточек почему-то нет — богатая замена стикером.
        # ВАЖНО: запасная поверхность обязана быть SRCALPHA, иначе это чёрный непрозрачный прямоугольник:
        _fallback_card = pygame.Surface((120, 150), pygame.SRCALPHA)
        _fallback_card.fill((255, 70, 120, 255))
        pygame.draw.line(_fallback_card, (20, 20, 30), (0, 0), (119, 149), 3)
        pygame.draw.line(_fallback_card, (20, 20, 30), (119, 0), (0, 149), 3)
        for stem in SERGEY_ALL_17_STEMS:
            self.sergey_card.setdefault(stem, self.sergey.get(stem) or _fallback_card)

        # Запасной список fallback, если processed не лежит (никогда в норме, но пусть игра стартует)
        if not self.sergey:
            for jpg in sorted(asset("sergey").glob("*.jpg")):
                im = _safe_load(jpg)
                self.sergey[jpg.stem] = scale_smooth(im, im.get_width() * 0.15, 150)
                self.sergey_card[jpg.stem] = scale_smooth(im, 240, 290)

        # Аня (на арене — стикер `anya_cut`, в портретах — `anya_portrait` и целая `anya_cut`)
        ap = asset("processed", "anya", "anya_cut.png")
        im = _safe_load(ap if ap.exists() else asset("anya-sergeysgf", "anya.jpg"))
        bb = im.get_bounding_rect(min_alpha=15) if ap.exists() else im.get_rect()
        if bb.width < 8:
            bb = im.get_rect()
        sil_a = im.subsurface(bb).copy()
        # Убираем узкую вертикальную полоску синего стула справа за спиной Ани (b > r + 22 в правом верхнем секторе) —
        # волосы Ани тёпло-коричневые (r > b), поэтому их фильтр не задевает вообще! Исходный PNG не трогаем.
        try:
            import numpy as np
        except ImportError:
            np = None

        aw, ah = sil_a.get_size()
        if np is not None:
            x0, y1 = int(aw * 0.56), int(ah * 0.46)
            pa = pygame.surfarray.pixels_alpha(sil_a)
            prgb = pygame.surfarray.pixels3d(sil_a)
            sub_rgb = prgb[x0:aw, 0:y1].astype(np.int16)
            sub_a = pa[x0:aw, 0:y1]
            chair_mask = (sub_a > 0) & (sub_rgb[:, :, 2] > sub_rgb[:, :, 0] + 22)
            sub_a[chair_mask] = 0
            prgb[x0:aw, 0:y1][chair_mask] = 0
            del pa, prgb
        bb_a2 = sil_a.get_bounding_rect(min_alpha=15)
        if bb_a2.w > 8 and bb_a2.h > 8:
            sil_a = sil_a.subsurface(bb_a2).copy()
        self.anya_cut = scale_smooth(sil_a, int(round(sil_a.get_width() * 160.0 / max(1, sil_a.get_height()))), 160)
        self.anya_battle = scale_smooth(sil_a, int(round(sil_a.get_width() * 132.0 / max(1, sil_a.get_height()))), 132)

        card_p = pdir / "anya" / "anya_card.png"
        if card_p.exists():
            ic = _safe_load(card_p)
            self.anya_card = scale_smooth(ic, *self._fit_wh(ic, 300))
        else:
            self.anya_card = scale_smooth(_safe_load(asset("anya-sergeysgf", "anya.jpg")), 240, 280)

        por_p = pdir / "anya" / "anya_portrait_circle.png"
        self.anya_portrait = _safe_load(por_p) if por_p.exists() else self.anya_cut

        # Два фото Ани для галереи: (1) настоящее фото, (2) фотошоп/ИИ — честно подписано!
        real_p = asset("anya-sergeysgf", "anya.jpg")
        rp = _safe_load(real_p, alpha=False)
        self.anya_photo_real = scale_smooth(rp, *self._fit_max(rp, 540))
        ep = asset("anya-sergeysgf", "photo_2026-12-20_19-55-17.jpg")
        epim = _safe_load(ep, alpha=False)
        self.extra_photo = scale_smooth(epim, *self._fit_max(epim, 540))

        # Фам Суль — готовые листы из 2.webp, 3.webp и клипов 1/4/5
        fem_proc = pdir / "famsul"
        meta_p = fem_proc / "sheets.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}

        def build_anim(key: str, target_h: int) -> SpriteSheetAnimation | None:
            info = meta.get(key)
            if not info:
                return None
            sheet = _safe_load(fem_proc / info["file"])
            fw, fh = int(info["frame_w"]), int(info["frame_h"])
            count, cols = int(info["count"]), int(info["cols"])
            frames = []
            sc = target_h / max(1, fh)
            tw, th = max(4, int(round(fw * sc))), max(4, target_h)
            for i in range(count):
                cx, cy = i % cols, i // cols
                cell = pygame.Surface((fw, fh), pygame.SRCALPHA)
                cell.blit(sheet, (0, 0), pygame.Rect(cx * fw, cy * fh, fw, fh))
                # Выравнивание по нижней опоре кадра для боевого idle (там стопы внизу):
                frames.append(scale_smooth(cell, tw, th))
            return SpriteSheetAnimation(frames, info.get("durations", [50] * count))

        # Фам Суль для боя: кропаем по ОБЩЕМУ union bbox фигуры во всех 21 кадрах — высота фигуры ~124px, без пустых полей:
        self.famsul_idle = None
        info_idle = meta.get("famsul_idle")
        if info_idle:
            sh = _safe_load(fem_proc / info_idle["file"])
            fw, fh, cnt, cols = int(info_idle["frame_w"]), int(info_idle["frame_h"]), int(info_idle["count"]), int(info_idle["cols"])
            raw_cells = []
            for i in range(cnt):
                cx, cy = i % cols, i // cols
                cell = pygame.Surface((fw, fh), pygame.SRCALPHA)
                cell.blit(sh, (0, 0), pygame.Rect(cx * fw, cy * fh, fw, fh))
                raw_cells.append(cell)
            ux0, uy0, ux1, uy1 = fw, fh, 0, 0
            for cell in raw_cells:
                bb = cell.get_bounding_rect(min_alpha=20)
                if bb.width > 4 and bb.height > 4:
                    ux0 = min(ux0, bb.left); uy0 = min(uy0, bb.top)
                    ux1 = max(ux1, bb.right); uy1 = max(uy1, bb.bottom)
            urect = pygame.Rect(ux0, uy0, max(8, ux1 - ux0), max(8, uy1 - uy0))
            fig_h = 124
            sc = fig_h / float(urect.h)
            fw2, fh2 = max(16, int(round(urect.w * sc))), fig_h
            cropped_idle = [scale_smooth(cell.subsurface(urect).copy(), fw2, fh2) for cell in raw_cells]
            self.famsul_idle = SpriteSheetAnimation(cropped_idle, info_idle.get("durations", [45] * cnt))

        # Голова Фам Суль для ВРАЩАЮЩИХСЯ снарядов: выбираем из 45 кадров самый полный (не подрезанный краем клетки!)
        self.famsul_head = build_anim("famsul_head", 92)
        self.famsul_head_base = None
        self.famsul_head_frames = []
        info_h = meta.get("famsul_head")
        if info_h:
            sh = _safe_load(fem_proc / info_h["file"])
            fw, fh, cnt, cols = int(info_h["frame_w"]), int(info_h["frame_h"]), int(info_h["count"]), int(info_h["cols"])
            best_score = -1.0
            best_img = None
            for i in range(cnt):
                cx, cy = i % cols, i // cols
                cell = pygame.Surface((fw, fh), pygame.SRCALPHA)
                cell.blit(sh, (0, 0), pygame.Rect(cx * fw, cy * fh, fw, fh))
                bb = cell.get_bounding_rect(min_alpha=20)
                if bb.w < 8 or bb.h < 8:
                    continue
                margin = min(bb.left, bb.top, fw - bb.right, fh - bb.bottom)
                full_bonus = 3.0 if margin >= 4 else 1.0
                score = (bb.w * bb.h) * full_bonus
                if score > best_score:
                    best_score = score
                    best_img = cell.subsurface(bb).copy()
            if best_img is not None:
                mw = max(best_img.get_width(), best_img.get_height())
                hs = 44.0 / max(1.0, mw)
                self.famsul_head_base = scale_nearest(best_img, (max(8, int(round(best_img.get_width() * hs))), max(8, int(round(best_img.get_height() * hs)))))
            fframes = []
            for i in range(cnt):
                cx, cy = i % cols, i // cols
                cell = pygame.Surface((fw, fh), pygame.SRCALPHA)
                cell.blit(sh, (0, 0), pygame.Rect(cx * fw, cy * fh, fw, fh))
                bb = cell.get_bounding_rect(min_alpha=20)
                if bb.w < 4 or bb.h < 4:
                    continue
                sub = cell.subsurface(bb).copy()
                sc_h = 44.0 / max(sub.get_width(), sub.get_height())
                im2 = scale_nearest(sub, (max(8, int(round(sub.get_width() * sc_h))), max(8, int(round(sub.get_height() * sc_h)))))
                sq = pygame.Surface((54, 54), pygame.SRCALPHA)
                sq.blit(im2, im2.get_rect(center=(27, 27)))
                fframes.append(sq)
            self.famsul_head_frames = fframes
        if self.famsul_idle and self.famsul_idle.frames:
            self.famsul_idle_preview = self.famsul_idle.frames[0]
        for num in (1, 4, 5):
            anim = build_anim(f"famsul_card{num}", 230)
            if anim:
                self.famsul_cards[num] = anim

        self.vlad_card = scale_smooth(_safe_load(pdir / "vlad_card.png"), 230, 230) if (pdir / "vlad_card.png").exists() else None
        vs_p = pdir / "vlad_sticker.png"
        if vs_p.exists():
            vs = _safe_load(vs_p)
            self.vlad_sticker = scale_smooth(vs, *self._fit_max(vs, 220))
        else:
            self.vlad_sticker = self.vlad_card

    @staticmethod
    def _fit_wh(surf: pygame.Surface, target_h: int) -> tuple[int, int]:
        sc = target_h / max(1, surf.get_height())
        return max(4, int(round(surf.get_width() * sc))), target_h

    @staticmethod
    def _fit_max(surf: pygame.Surface, max_side: int) -> tuple[int, int]:
        sc = max_side / max(1, max(surf.get_width(), surf.get_height()))
        return max(8, int(round(surf.get_width() * sc))), max(8, int(round(surf.get_height() * sc)))

    def set_sergey_background(self, enabled: bool) -> None:
        """Toggle the reversible experiment: full original photos or cut-out sprites."""
        if enabled:
            if self._sergey_background is None and getattr(AssetLibrary, "_full_photo_cache", None) is not None:
                self._sergey_background = AssetLibrary._full_photo_cache
            if self._sergey_background is None:
                normal, big = {}, {}
                for stem in SERGEY_ALL_17_STEMS:
                    path = asset("sergey", stem + ".jpg")
                    if not path.exists():
                        continue
                    src = _safe_load(path, alpha=False)
                    for dest, height in ((normal, self.SERGEY_BATTLE_H), (big, 300)):
                        width = max(1, round(src.get_width() * height / src.get_height()))
                        dest[stem] = scale_smooth(src, width, height)
                self._sergey_background = (normal, big)
                AssetLibrary._full_photo_cache = self._sergey_background
            normal, big = self._sergey_background
            self.sergey = {**self._sergey_cut, **normal}
            self.sergey_big = {**self._sergey_big_cut, **big}
            self.eye_rel_in_img = dict(self._sergey_cut_eyes)
            # Eye centres measured in the uncut original JPEGs, not in the cut-out.
            self.eye_rel_in_img.update({
                "lasers": ((310 / 672, 617 / 1536), (382 / 672, 617 / 1536)),
                "lasers2": ((246 / 560, 468 / 1280), (310 / 560, 468 / 1280)),
                # lasers3.jpg (848x1251, «67 OKAK»): центры глаз за очками Сергея:
                "lasers3": ((362 / 848, 498 / 1251), (481 / 848, 498 / 1251)),
            })
        else:
            self.sergey = dict(self._sergey_cut)
            self.sergey_big = dict(self._sergey_big_cut)
            self.eye_rel_in_img = dict(self._sergey_cut_eyes)

    def sergey_eye_positions(self, stem: str, img_rect: pygame.Rect) -> list[tuple[float, float]]:
        """Возвращает координаты двух глаз на экране для ТОГО прямоугольника кадра, который реально рисуется!

        img_rect — `img.get_rect(midbottom=...)` боевого стикера `self.sergey[stem]`, который сейчас на экране!
        Точки вычислены из реальных пиксельных центров глаз исходного `_cut.png` через его alpha bbox —
        то есть они гарантированно лежат на зрачках этой самой картинки, а не «примерно в голове».
        """
        pts = self.eye_rel_in_img.get(stem)
        if pts is None:
            # Для лазерной атаки при карточном спрайте точки считаются отдельно — резервные пропорции лица:
            return [(img_rect.left + img_rect.w * 0.44, img_rect.top + img_rect.h * 0.34),
                    (img_rect.left + img_rect.w * 0.56, img_rect.top + img_rect.h * 0.34)]
        return [
            (img_rect.left + img_rect.w * pts[0][0], img_rect.top + img_rect.h * pts[0][1]),
            (img_rect.left + img_rect.w * pts[1][0], img_rect.top + img_rect.h * pts[1][1]),
        ]

    def famsul_sprite_frame(self, t: float, variant: int = 0) -> pygame.Surface:
        if self.famsul_idle and self.famsul_idle.frames:
            return self.famsul_idle.frame_at(t)
        s = pygame.Surface((110, 140), pygame.SRCALPHA)
        pygame.draw.rect(s, (244, 120, 180), s.get_rect(), border_radius=12)
        return s

    def _make_famsul_standing_cutout(self) -> pygame.Surface:
        """Чистая стоящая фигурка Фам Суль на арене (без карт-рамок и без поз на полу).

        Лист `famsul_idle` (21 кадр) — это позы свернувшись/на полу с белой обводкой стикера.
        Для живого сопровождения Сергея на траве нужна стоящая фигурка в её узнаваемой
        розово-чёрной гамме с настоящей чиби-головой `famsul_head_base` из листа голов.
        """
        if getattr(self, "_famsul_standing_cache", None) is not None:
            return self._famsul_standing_cache
        w, h = 108, 136
        sf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Мягкая тень ног на земле (эллипс внутри альфы, без квадратного фона)
        pygame.draw.ellipse(sf, (20, 42, 22, 95), (18, h - 14, w - 36, 14))
        # Ножки и сапожки:
        pygame.draw.rect(sf, (54, 40, 56), (42, h - 36, 9, 24), border_radius=4)
        pygame.draw.rect(sf, (54, 40, 56), (57, h - 36, 9, 24), border_radius=4)
        pygame.draw.ellipse(sf, (26, 20, 30), (36, h - 16, 17, 9))
        pygame.draw.ellipse(sf, (26, 20, 30), (55, h - 16, 17, 9))
        # Платье в стиле Пандемониума (чёрное с розовым подъюбником и розовой каймой):
        skirt = [(54, 44), (78, 52), (88, 104), (20, 104), (30, 52)]
        pygame.draw.polygon(sf, (38, 26, 46), skirt)
        pygame.draw.polygon(sf, (232, 92, 176), [(20, 98), (88, 98), (90, 105), (18, 105)])
        pygame.draw.polygon(sf, (255, 156, 214), [(40, 48), (54, 86), (68, 48), (62, 45), (54, 62), (46, 45)])
        # Блики складок:
        for dx in (-22, -8, 8, 22):
            pygame.draw.line(sf, (72, 44, 84), (54 + dx // 2, 58), (54 + dx, 96), 2)
        # Ручки (одной рукой держит маленькую рюмку розового цвета!):
        pygame.draw.line(sf, (38, 26, 46), (31, 56), (20, 80), 9)
        pygame.draw.line(sf, (38, 26, 46), (77, 56), (90, 72), 9)
        pygame.draw.circle(sf, (246, 212, 206), (20, 81), 5)
        pygame.draw.circle(sf, (246, 212, 206), (90, 72), 5)
        # Маленький бокалчик в руке:
        pygame.draw.rect(sf, (225, 240, 255), (84, 58, 13, 14), width=2, border_radius=3)
        pygame.draw.rect(sf, (236, 92, 182), (86, 63, 9, 8))
        # Настоящая чиби-голова из листа Фам Суль (37×44 -> увеличиваем аккуратно до ~56×67):
        hb = getattr(self, "famsul_head_base", None)
        if hb is not None and hb.get_width() > 0:
            head = pygame.transform.scale(hb, (58, 69))
            hr = head.get_rect(center=(w // 2, 38))
            sf.blit(head, hr)
        self._famsul_standing_cache = sf
        return sf

    def famsul_battle_surface(self, t: float) -> pygame.Surface:
        """Стоящая чистая фигура Фам Суль на арене (дышит/покачивается, рисуется по `midbottom` ног)."""
        base = self.famsul_sprite_frame(t)
        sc = 1.0 + 0.014 * math.sin(t * 3.2)
        w = max(1, int(round(base.get_width() * sc)))
        h = max(1, int(round(base.get_height() * sc)))
        if (w, h) == base.get_size():
            return base
        return pygame.transform.smoothscale(base, (w, h))

    # ------------------------------------------------------------------
    # 48 настоящих эмоций (`em_outline_shadow_83.png` НЕ берётся!)
    # ------------------------------------------------------------------
    def _load_emotes(self) -> None:
        global VALID_EMOTE_NAMES
        em_dir = asset("emotes")
        self.emotes.clear()
        for p in sorted(em_dir.glob("*.png"), key=lambda x: x.stem):
            if p.stem == "em_outline_shadow_83":
                continue
            self.emotes[p.stem] = _safe_load(p)
        # Ключи совпадают с именами файлов. Названия файлов не должны различаться
        # только регистром, иначе часть эмоций пропадёт на Windows и macOS.
        self.emote_names = sorted(self.emotes.keys())
        VALID_EMOTE_NAMES = list(self.emote_names)
        for name, surf in self.emotes.items():
            self.emote_scaled2[name] = scale_nearest(surf, 2)
            self.emote_scaled3[name] = scale_nearest(surf, 3)

    def emote_surf(self, name: str, scale_level: int = 2) -> pygame.Surface:
        if not self.emote_names:
            s = pygame.Surface((32, 32), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 230, 70), (16, 16), 14)
            return s
        # Точное попадание по регистру — лучший вариант; затем fallback по lower()
        key = name if name in self.emotes else None
        if key is None:
            low = str(name).lower()
            for k in self.emote_names:
                if k.lower() == low:
                    key = k
                    break
        if key is None:
            key = self.emote_names[len(str(name)) % len(self.emote_names)]
        if scale_level >= 3:
            return self.emote_scaled3.get(key, self.emotes[key])
        if scale_level <= 1:
            return self.emotes[key]
        return self.emote_scaled2.get(key, self.emotes[key])

    # ------------------------------------------------------------------
    # 220 курсоров (220 слотов, включая пустые с указанием номера слота!)
    # ------------------------------------------------------------------
    def _load_cursors(self) -> None:
        tdir = asset("kenney_cursor-pixel-pack", "Tiles")
        for i in range(220):
            p = tdir / f"tile_{i:04d}.png"
            self.cursors_raw[i] = scale_nearest(_safe_load(p), 1.0) if p.exists() else pygame.Surface((16, 16), pygame.SRCALPHA)

    @property
    def nonempty_cursors(self) -> list[int]:
        return [i for i in range(220) if i not in EMPTY_CURSOR_INDICES]

    def cursor_surface(self, cursor_id: int, size_px: int = 32) -> pygame.Surface:
        """Курсор пака в указанном размере: по умолчанию 16×16 ×2 = 32×32 px!"""
        cid = max(0, min(219, int(cursor_id)))
        key = (cid, int(size_px))
        if key not in self.cursors_big:
            raw = self.cursors_raw.get(cid)
            if raw is None:
                raw = self.cursors_raw[26]
            self.cursors_big[key] = scale_nearest(raw, (size_px, size_px))
        return self.cursors_big[key]

    # ------------------------------------------------------------------
    # Трава без швов и процедурный декор поля боя
    # ------------------------------------------------------------------
    def _load_farm(self) -> None:
        gp = asset("processed", "terrain", "grass_patch.png")
        self.grass_base = pygame.image.load(str(gp)).convert_alpha() if gp.exists() else pygame.Surface((64, 64)).convert_alpha()

        # Чанк 256×256 собирается ТОЛЬКО чистой плиткой grass_patch БЕЗ поворотов (швы 0, тёмных точек 0!),
        # а цветочки и растения размещаются игрой как МИРОВЫЕ декорации отдельно — они никогда не режутся на стыках!
        self.grass_chunks = []
        g = self.grass_base
        gw = g.get_width()
        for _ in range(1):
            chunk = pygame.Surface((256, 256)).convert_alpha()
            for y in range(0, 256, gw):
                for x in range(0, 256, gw):
                    chunk.blit(g, (x, y))
            self.grass_chunks.append(chunk)

        stp = asset("processed", "terrain", "stone_tile.png")
        self.stone_tile = pygame.image.load(str(stp)).convert_alpha() if stp.exists() else self.grass_base

        # Полноценные деревья вместо квадратного тайла: круглое с ярусами кроны и
        # верхушкой + сосна для разнообразия (процедурные, в стиле пака):
        self.tree_surf = make_tree_surface()
        self.tree_pine_surf = make_pine_surface()
        # Кусты процедурные, три варианта (вместо квадратного тайла 46×40) + флаг Израиля одним спрайтом:
        # Полотно 92px (как у процедурной функции): внешние комки листвы не обрезаются краем:
        self.bush_surfs = [make_bush_surface(92, 54, seed=11, variant=v) for v in range(3)]
        self.bush_surf = self.bush_surfs[0]
        self.flag_surf = make_israel_flag_surface()
        self.cork_surf = make_cork_surface(26, 18)
        self.cork_giant_surf = make_cork_surface(130, 90)
        self.burger_surf = make_burger_surface(44, 34)
        self.bomb_surf = make_bomb_surface(28, 34)
        self.rocket_surf = make_rocket_surface(24, 62)
        # Цельный ящик и бочка нарисованы на чистом альфа-фоне (без тёмного квадрата 1px по периметру, который есть у tile_0090):
        self.crate_surf = make_crate_surface(42, 44)
        self.barrel_surf = make_barrel_surface(34, 44)

        # Синяя баночка маны нарисована векторно (яркая колба с пробкой — на 100% отличима от сердечка!)
        pot = pygame.Surface((26, 34), pygame.SRCALPHA)
        pygame.draw.rect(pot, (186, 128, 70), (9, 2, 8, 6), border_radius=2)
        pygame.draw.rect(pot, (70, 32, 22), (8, 7, 10, 3))
        pygame.draw.rect(pot, (74, 188, 255), (4, 12, 18, 18), border_radius=6)
        pygame.draw.circle(pot, (74, 188, 255), (13, 20), 10)
        pygame.draw.rect(pot, (25, 112, 204), (7, 23, 12, 5), border_radius=2)
        pygame.draw.rect(pot, (136, 229, 255), (7, 14, 3, 9), border_radius=1)
        pygame.draw.rect(pot, (220, 250, 255), (9, 15, 3, 3))
        pygame.draw.rect(pot, (118, 79, 48), (10, 3, 6, 2))
        pygame.draw.rect(pot, (230, 240, 255), (5, 12, 16, 17), width=2, border_radius=6)
        self.potion_surf = pot
        try:
            import numpy as np
        except ImportError:
            np = None

        def _recolor_potion(base_col: tuple[int, int, int], dark_col: tuple[int, int, int], hi_col: tuple[int, int, int]) -> pygame.Surface:
            s = pot.copy()
            if np is None:
                # Без NumPy оставляем базовую сине-голубую баночку: цветовое различие
                # зелий не критично, главное — предметы остаются на месте.
                return s
            prgb = pygame.surfarray.pixels3d(s)
            pa = pygame.surfarray.pixels_alpha(s)
            for src_rgb, dst_rgb in (
                ((74, 188, 255), base_col),
                ((25, 112, 204), dark_col),
                ((136, 229, 255), hi_col),
            ):
                m = (pa > 0) & (prgb[:, :, 0] == src_rgb[0]) & (prgb[:, :, 1] == src_rgb[1]) & (prgb[:, :, 2] == src_rgb[2])
                prgb[m] = dst_rgb
            del prgb, pa
            return s

        health = _recolor_potion((239, 76, 102), (172, 36, 67), (255, 166, 180))
        # Белый крест явно отличает лечебное зелье от маны.
        pygame.draw.rect(health, (255, 242, 239, 255), (11, 20, 4, 7))
        pygame.draw.rect(health, (255, 242, 239, 255), (9, 22, 8, 3))
        self.health_potion_surf = health

        # Зелёное зелье отравления (пузырьки + ядовитая капля):
        poison = _recolor_potion((74, 212, 82), (28, 128, 42), (168, 255, 148))
        pygame.draw.circle(poison, (220, 255, 160, 255), (14, 20), 2)
        pygame.draw.circle(poison, (220, 255, 160, 255), (10, 25), 1)
        pygame.draw.circle(poison, (220, 255, 160, 255), (17, 24), 1)
        pygame.draw.rect(poison, (20, 74, 24, 255), (12, 16, 2, 2))
        self.poison_potion_surf = poison

        # Радужное зелье (вертикальные полосы всех цветов + золотая звезда):
        rainbow = pot.copy()
        if np is not None:
            rb_cols = np.array([
                (255, 78, 92), (255, 164, 58), (255, 232, 74),
                (84, 228, 116), (72, 198, 255), (186, 102, 255),
            ], dtype=np.float32)
            prgb = pygame.surfarray.pixels3d(rainbow)
            pa = pygame.surfarray.pixels_alpha(rainbow)
            xs = np.clip((np.arange(rainbow.get_width()) - 4) // 3, 0, len(rb_cols) - 1)
            stripes = rb_cols[xs][:, None, :]
            m_base = (pa > 0) & (prgb[:, :, 0] == 74) & (prgb[:, :, 1] == 188) & (prgb[:, :, 2] == 255)
            m_dark = (pa > 0) & (prgb[:, :, 0] == 25) & (prgb[:, :, 1] == 112) & (prgb[:, :, 2] == 204)
            m_hi = (pa > 0) & (prgb[:, :, 0] == 136) & (prgb[:, :, 1] == 229) & (prgb[:, :, 2] == 255)
            stripes_full = np.broadcast_to(stripes, prgb.shape)
            prgb[m_base] = stripes_full[m_base].astype(np.uint8)
            prgb[m_dark] = np.clip(stripes_full[m_dark] * 0.72, 0, 255).astype(np.uint8)
            prgb[m_hi] = np.clip(stripes_full[m_hi] + (255.0 - stripes_full[m_hi]) * 0.45, 0, 255).astype(np.uint8)
            del prgb, pa
        pygame.draw.line(rainbow, (255, 255, 240, 255), (13, 17), (13, 25), 2)
        pygame.draw.line(rainbow, (255, 255, 240, 255), (9, 21), (17, 21), 2)
        self.rainbow_potion_surf = rainbow

        # Синее зелье скорости (насыщенный кобальт + белая молния/стрелка >>):
        speed = _recolor_potion((36, 108, 255), (16, 54, 168), (140, 198, 255))
        pygame.draw.lines(speed, (255, 255, 255, 255), False, [(9, 19), (12, 22), (9, 25)], 2)
        pygame.draw.lines(speed, (255, 255, 255, 255), False, [(14, 19), (17, 22), (14, 25)], 2)
        self.speed_potion_surf = speed

        # Зелье Влада (бирюзово-золотая колба + яркая буква «V»):
        vlad = _recolor_potion((48, 226, 208), (18, 128, 134), (178, 255, 246))
        pygame.draw.rect(vlad, (255, 214, 72, 255), (5, 12, 16, 17), width=2, border_radius=6)
        pygame.draw.lines(vlad, (255, 244, 140, 255), False, [(9, 18), (13, 26), (17, 18)], 2)
        self.vlad_potion_surf = vlad

        # Фиолетовое зелье телепортации (звёздный портал в центре):
        teleport = _recolor_potion((174, 78, 255), (96, 30, 172), (226, 174, 255))
        pygame.draw.circle(teleport, (250, 232, 255, 255), (13, 21), 5, width=1)
        pygame.draw.line(teleport, (255, 255, 255, 255), (13, 16), (13, 26), 1)
        pygame.draw.line(teleport, (255, 255, 255, 255), (8, 21), (18, 21), 1)
        pygame.draw.circle(teleport, (255, 255, 255, 255), (13, 21), 1)
        self.teleport_potion_surf = teleport

    # ------------------------------------------------------------------
    # kenney_pixel-shmup — самолёты, ракеты, пули, аптечки
    # ------------------------------------------------------------------
    def _load_shmup(self) -> None:
        sdir = asset("kenney_pixel-shmup", "Ships")
        for i in range(24):
            p = sdir / f"ship_{i:04d}.png"
            self.ships[i] = scale_nearest(_safe_load(p), 1.8) if p.exists() else scale_nearest(_safe_load(p), 1.8)
        tdir = asset("kenney_pixel-shmup", "Tiles")
        for i in range(120):
            p = tdir / f"tile_{i:04d}.png"
            if p.exists():
                self.shmup_tiles[i] = scale_nearest(_safe_load(p), 2.0)

        # Бомба из кенни `shmup_tiles[17]` (ракета с красным наконечником, смотрит вверх) — повернём носом ВНИЗ для сброса сверху
        raw_bomb = self.shmup_tiles.get(17) or make_tomato_surface(28)

    def ship_rotated(self, ship_id: int, angle_rad: float, scale_factor: float = 1.0) -> pygame.Surface:
        """Поворачивает самолёт (в исходнике носом ВВЕРХ) по вектору полёта (dx,dy) -> angle_rad=atan2(dy,dx)."""
        sid = max(0, min(23, int(ship_id)))
        rot_arg = (round((-math.degrees(angle_rad) - 90.0) / 6.0)) * 6
        sf = round(float(scale_factor), 2)
        ck = (sid, int(rot_arg) % 360, sf)
        if ck not in self.ships_rot_cache:
            base = self.ships.get(sid) or next(iter(self.ships.values()))
            scaled = base if sf == 1.0 else scale_nearest(base, sf)
            self.ships_rot_cache[ck] = pygame.transform.rotate(scaled, float(rot_arg))
        return self.ships_rot_cache[ck]

    # ------------------------------------------------------------------
    # kenney_input-prompts-pixel — иконки всех клавиш, включая текстовые плашки 67
    # ------------------------------------------------------------------
    def _load_inputs(self) -> None:
        tdir = asset("kenney_input-prompts-pixel", "Tiles")
        needed: set[int] = {
            67, 76, 77, 78, 79, 80, 289,
            *range(51, 61), *range(85, 95), *range(120, 129), *range(155, 162),
        }
        for base, n in ((235, 3), (255, 2), (221, 2), (187, 2), (189, 2), (223, 2)):
            for i in range(n):
                needed.add(base + i)
        for idx in needed:
            p = tdir / f"tile_{idx:04d}.png"
            if p.exists():
                self.input_tiles[idx] = _safe_load(p)

    def draw_binding_icon(self, surf: pygame.Surface, b: dict, center: tuple[int, int], scale: float = 2.2, highlight: bool = False) -> pygame.Rect:
        kind, code = binding_icon_info(b)
        if kind == "prompt":
            tile = self.input_tiles.get(code)
            # Если в паке нет индекса 289 (Esc) — рисуем плашку 67 с текстом Esc!
            if tile is None or code not in self.input_tiles:
                kind, code = "text", "Esc"
            else:
                w, h = max(22, int(round(16 * scale))), max(22, int(round(16 * scale)))
                r = pygame.Rect(0, 0, w, h)
                r.center = center
                if highlight:
                    halo = pygame.Surface((w + 10, h + 10), pygame.SRCALPHA)
                    pygame.draw.rect(halo, (255, 210, 80, 155), halo.get_rect(), border_radius=8)
                    surf.blit(halo, (r.x - 5, r.y - 5))
                surf.blit(pygame.transform.scale(tile, (w, h)), r)
                return r

        if kind == "wide":
            n = int(code % 100)
            start = int(code // 100)
            w = max(28, int(round(16 * n * scale)))
            h = max(22, int(round(16 * scale)))
            r = pygame.Rect(0, 0, w, h)
            r.center = center
            tmp = pygame.Surface((16 * n, 16), pygame.SRCALPHA)
            for i in range(n):
                t = self.input_tiles.get(start + i)
                if t is not None:
                    tmp.blit(t, (i * 16, 0))
            surf.blit(pygame.transform.scale(tmp, (w, h)), r)
            if start == 235:
                # В наборе Kenney широкая клавиша Space — пустой белый брусок: подписываем её «Space»!
                lbl = "Space"
                fs = max(10, min(18, int(h * 0.44)))
                f = _small_font(fs)
                if f.size(lbl)[0] > w - 10:
                    f = _small_font(max(9, fs - 4))
                draw_text(surf, f, lbl, r.center, (34, 38, 56), anchor="center")
            return r

        if kind == "arrow":
            base = self.input_tiles.get(67) or pygame.Surface((16, 16), pygame.SRCALPHA)
            w, h = int(16 * scale), int(16 * scale)
            r = pygame.Rect(0, 0, w, h)
            r.center = center
            surf.blit(pygame.transform.scale(base, (w, h)), r)
            cx, cy = center
            pts_map = {
                "↑": [(cx, cy - int(h * 0.28)), (cx - int(w * 0.24), cy + 1), (cx + int(w * 0.24), cy + 1)],
                "↓": [(cx, cy + int(h * 0.28)), (cx - int(w * 0.24), cy - 1), (cx + int(w * 0.24), cy - 1)],
                "←": [(cx - int(w * 0.26), cy), (cx + 1, cy - int(h * 0.25)), (cx + 1, cy + int(h * 0.25))],
                "→": [(cx + int(w * 0.26), cy), (cx - 1, cy - int(h * 0.25)), (cx - 1, cy + int(h * 0.25))],
            }
            ch = {1: "↑", 2: "↓", 3: "←", 4: "→"}.get(int(code), "↑")
            pygame.draw.polygon(surf, (36, 40, 56), pts_map[ch])
            return r

        # Ветка kind == "text": плашка клавиши 67 + короткая читаемая подпись клавиши по центру!
        base = self.input_tiles.get(67) or pygame.Surface((16, 16), pygame.SRCALPHA)
        w, h = max(28, int(16 * scale)), max(22, int(15 * scale))
        r = pygame.Rect(0, 0, w, h)
        r.center = center
        surf.blit(pygame.transform.scale(base, (w, h)), r)
        label = ""
        if isinstance(code, str):
            label = code
        else:
            sc = int(code)
            pair = SCANCODE_LABELS.get(sc)
            if pair:
                label = pair[0]
            else:
                label = pygame.key.name(pygame.key.key_code(str(b.get("key", "K")))) if b.get("key") else "?"
        short = {
            "Backspace": "Back", "Caps Lock": "Caps", "Shift": "Shift", "Space": "Space",
            "Лев. Ctrl": "Ctrl", "Прав. Ctrl": "Ctrl", "Ctrl": "Ctrl", "Alt": "Alt",
            "Enter": "Enter", "Tab": "Tab", "Escape": "Esc", "Лев. Alt": "Alt",
        }.get(label, label)
        if len(short) > 5:
            short = short[:4]
        fsize = max(10, min(16, int(h * 0.42)))
        f = _small_font(fsize)
        if f.size(short)[0] > w - 4:
            f = _small_font(max(9, fsize - 3))
        draw_text(surf, f, short, r.center, (34, 38, 56), anchor="center")
        return r

    def _load_telegram_shots(self) -> None:
        tdir = asset("sergeys-bad-telegram-msgs")
        self.telegram_shots = []
        for p in sorted(tdir.glob("*.png"), key=lambda x: x.name):
            im = pygame.image.load(str(p))
            self.telegram_shots.append((p.stem, im.convert_alpha()))


_PROMPT_FONT_CACHE: dict[int, pygame.font.Font] = {}


def _small_font(size: int) -> pygame.font.Font:
    if size not in _PROMPT_FONT_CACHE:
        # Используем Pixeloid (с путём через asset) для идеального совпадения стиля!
        p = asset("fonts", "pixeloid", "PixeloidSans-Bold.ttf")
        _PROMPT_FONT_CACHE[size] = load_font(p, size) if p.exists() else pygame.font.Font(None, size)
    return _PROMPT_FONT_CACHE[size]
