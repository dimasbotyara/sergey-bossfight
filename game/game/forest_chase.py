# -*- coding: utf-8 -*-
"""Погоня за Святым Тун Тун Тун Сахуром (конец дня 1).

Игрок — слабый Сергей, за ним две девушки. Лес — фиксированная карта
(без рандома: один и тот же путь всегда), тропа с поворотами, выйти из леса
нельзя. Святой Тун Тун Тун Сахур стоит ДАЛЕКО впереди, в глубине леса: до него
~30 секунд хода по петляющей тропе (`SAINT_START_S`). Подойди к нему — и начнётся погоня.

Музыка: на подходе играет фон леса — `assets/music/clutterfunk-verity-cryforme.mp3`
(лупа). Когда Святой взлетает и пускается прочь, её заменяет
`assets/music/Flow-x-Last-Sahur.mp3` (один раз, без повтора). После посадки Святого
фон САМ не возвращается: он включается только когда игрок заговорит со Святым.

Дроп 1 — 7.5 с; дроп 2 (сильнее, изнутри первого) — 22.675 с;
на 37.730 с блум утихает и Святой садится на землю.
Если трек закончился и в течение 5 секунд игрок не поговорит с ним — Святой улетает,
день проигран: экран «Начать заново».
"""
from __future__ import annotations

import math
import random

import pygame

from game.core.camera import Camera
from game.core.config import SPEAKER_ANYA, SPEAKER_FAMSUL
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.data.dialogue_lines import SERGEY_CHASE_CRIES
from game.data.story_day1 import SAINT_DIALOGUE
from game.game.dialogue_system import DialogueController
from game.game.story_sprites import WeakSergeySprites, strong_sergey_surface
from game.scenes.common import BaseScene
from game.ui.speech_bubble import bubble_lines, bubble_size, draw_bubble
from game.ui.widgets import current_theme

# ---------------------------------------------------------------------------
# Тропа (одна и та же всегда — никаких сидов)
# ---------------------------------------------------------------------------
TRAIL: tuple[tuple[float, float], ...] = (
    # Лес — один длинный СЕРПАНТИН: четыре широких прохода с разворотами.
    # Раскладка специально «просторная»: соседние проходы разведены на ~1 150 px,
    # то есть между коридорами (420 px) остаётся полноценная лесополоса —
    # срезать дорогу через деревья негде, и в стене леса нет дыр.
    (0.0, 0.0), (25.0, -115.0), (40.0, -235.0), (45.0, -350.0),
    (35.0, -470.0), (15.0, -585.0), (-10.0, -705.0), (-35.0, -820.0),
    (-20.0, -955.0), (-70.0, -1080.0), (-150.0, -1190.0), (-260.0, -1270.0),
    (-385.0, -1320.0), (-520.0, -1340.0), (-640.0, -1375.0), (-755.0, -1355.0),
    (-875.0, -1330.0), (-995.0, -1310.0), (-1110.0, -1295.0), (-1230.0, -1295.0),
    (-1345.0, -1310.0), (-1465.0, -1335.0), (-1585.0, -1360.0), (-1700.0, -1380.0),
    (-1820.0, -1385.0), (-1940.0, -1355.0), (-2055.0, -1390.0), (-2160.0, -1450.0),
    (-2245.0, -1530.0), (-2320.0, -1625.0), (-2365.0, -1735.0), (-2390.0, -1855.0),
    (-2390.0, -1975.0), (-2365.0, -2095.0), (-2320.0, -2200.0), (-2245.0, -2300.0),
    (-2160.0, -2380.0), (-2055.0, -2440.0), (-1940.0, -2475.0), (-1820.0, -2490.0),
    (-1710.0, -2535.0), (-1600.0, -2530.0), (-1490.0, -2515.0), (-1380.0, -2495.0),
    (-1270.0, -2470.0), (-1160.0, -2450.0), (-1050.0, -2445.0), (-940.0, -2450.0),
    (-830.0, -2465.0), (-720.0, -2490.0), (-610.0, -2510.0), (-500.0, -2530.0),
    (-390.0, -2535.0), (-280.0, -2530.0), (-170.0, -2515.0), (-60.0, -2490.0),
    (50.0, -2465.0), (160.0, -2450.0), (270.0, -2445.0), (380.0, -2450.0),
    (490.0, -2470.0), (600.0, -2495.0), (710.0, -2515.0), (820.0, -2530.0),
    (930.0, -2535.0), (1040.0, -2525.0), (1150.0, -2510.0), (1260.0, -2485.0),
    (1370.0, -2460.0), (1480.0, -2450.0), (1600.0, -2505.0), (1715.0, -2540.0),
    (1820.0, -2600.0), (1905.0, -2680.0), (1980.0, -2780.0), (2025.0, -2885.0),
    (2050.0, -3005.0), (2050.0, -3125.0), (2025.0, -3245.0), (1980.0, -3355.0),
    (1905.0, -3450.0), (1820.0, -3530.0), (1715.0, -3590.0), (1600.0, -3625.0),
    (1480.0, -3640.0), (1370.0, -3600.0), (1260.0, -3595.0), (1150.0, -3600.0),
    (1040.0, -3615.0), (930.0, -3640.0), (820.0, -3665.0), (710.0, -3680.0),
    (600.0, -3685.0), (490.0, -3680.0), (380.0, -3660.0), (270.0, -3640.0),
    (160.0, -3615.0), (50.0, -3600.0), (-60.0, -3595.0), (-170.0, -3600.0),
    (-280.0, -3620.0), (-390.0, -3645.0), (-500.0, -3665.0), (-610.0, -3680.0),
    (-720.0, -3685.0), (-830.0, -3675.0), (-940.0, -3655.0), (-1050.0, -3635.0),
    (-1160.0, -3610.0), (-1270.0, -3595.0), (-1380.0, -3595.0), (-1490.0, -3605.0),
    (-1600.0, -3625.0), (-1710.0, -3650.0), (-1820.0, -3670.0), (-1940.0, -3655.0),
    (-2055.0, -3690.0), (-2160.0, -3750.0), (-2245.0, -3830.0), (-2320.0, -3930.0),
    (-2365.0, -4035.0), (-2390.0, -4155.0), (-2390.0, -4275.0), (-2365.0, -4395.0),
    (-2320.0, -4505.0), (-2245.0, -4600.0), (-2160.0, -4680.0), (-2055.0, -4740.0),
    (-1940.0, -4775.0), (-1820.0, -4790.0), (-1710.0, -4815.0), (-1600.0, -4830.0),
    (-1490.0, -4835.0), (-1380.0, -4830.0), (-1270.0, -4810.0), (-1160.0, -4785.0),
    (-1050.0, -4765.0), (-940.0, -4750.0), (-830.0, -4745.0), (-720.0, -4755.0),
    (-610.0, -4770.0), (-500.0, -4795.0), (-390.0, -4820.0), (-280.0, -4835.0),
    (-170.0, -4835.0), (-60.0, -4825.0), (50.0, -4805.0), (160.0, -4780.0),
    (270.0, -4760.0), (380.0, -4745.0), (490.0, -4745.0), (600.0, -4755.0),
    (710.0, -4775.0), (820.0, -4800.0), (930.0, -4820.0), (1040.0, -4835.0),
    (1150.0, -4835.0), (1260.0, -4825.0), (1370.0, -4800.0), (1480.0, -4780.0),
)

TRAIL_HALF_WIDTH = 210.0
TREE_RADIUS = 26.0
PLAYER_SPEED = 330.0
SAINT_SPEED = 268.0          # бежать можно быстрее, чем Святой летит — догнать реально

# Моменты трека (секунды):
DROP1_T = 7.5
DROP2_T = 22.675
LAND_T = 37.730
TRACK_LEN = 46.472           # длина «Flow x Last Sahur.mp3» (без повтора!)
LOSS_GRACE = 5.0             # секунд тишины после конца трека, чтобы подойти и поговорить

POWER_DUR = 5.0                # усиление Сергея (Святой Сахур наделяет силой) — долго и эпично
POWER_TRANSFORM_TAIL = 2.0     # последние 2 секунды усиления: спрайт Сергея трансформируется в СИЛЬНУЮ форму
FADEOUT_DUR = 1.15               # затемнение в конце дня
SAINT_ENCOUNTER_DIST = 300.0   # подошёл близко — Святой пробуждается и взлетает (+ музыка)
INTRO_FADE_DUR = 0.9             # появление в лесу: из черноты «прошёл час» — плавно
BG_MUSIC_DELAY = 1.0             # пауза после конца погони, потом снова фон леса
SAINT_TALK_DIST = 200.0        # дистанция начала разговора
TAKEOFF_T = 2.4                # долгая «вздыбливание из деревьев» перед погоней
ENTRANCE_CAP_Y = 150.0         # не пускаем игрока за вход (стена деревьев)


def _build_trail() -> tuple[list[pygame.Vector2], list[float], float]:
    pts = [pygame.Vector2(x, y) for x, y in TRAIL]
    segs = []
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        L = (b - a).length()
        segs.append(total)
        total += L
    segs.append(total)
    return pts, segs, total


_PTS, _SEGS, _TOTAL = _build_trail()

# Святой Сахур ждёт ГЛУБОКО в лесу: от входа до него ~9 000 px дуги тропы —
# это ~28 секунд непрерывного бега и ~30 секунд обычного хода по петляющей тропе.
# Значение выведено из полёта, чтобы Святой садился у самого КОНЦА тропы, а не
# «в воздухе посреди леса»: музыка стартует на взлёте, поэтому к началу погони
# уже сыграно TAKEOFF_T секунд и лететь ему остаётся LAND_T − TAKEOFF_T.
SAINT_FLIGHT = SAINT_SPEED * (LAND_T - TAKEOFF_T)     # ≈ 9 468 px за погоню
SAINT_START_S = _TOTAL - SAINT_FLIGHT - 120.0          # садится за 120 px до конца тропы


def trail_pos(s: float) -> pygame.Vector2:
    """Точка тропы по пройденной дуге s."""
    s = max(0.0, min(_TOTAL, s))
    for i, (a, b) in enumerate(zip(_PTS, _PTS[1:])):
        if s <= _SEGS[i + 1]:
            L = (b - a).length()
            t = 0.0 if L < 1e-6 else (s - _SEGS[i]) / L
            return a + (b - a) * t
    return _PTS[-1]


def trail_dir(s: float) -> pygame.Vector2:
    a = trail_pos(max(0.0, s - 8.0))
    b = trail_pos(min(_TOTAL, s + 8.0))
    d = b - a
    return d.normalize() if d.length_squared() > 1e-6 else pygame.Vector2(0, -1)


def closest_s(pos: pygame.Vector2) -> tuple[float, float]:
    """Ближайшая точка тропы: возвращает (дуга s, расстояние в метрах)."""
    best_s, best_d = 0.0, float("inf")
    for i, (a, b) in enumerate(zip(_PTS, _PTS[1:])):
        ab = b - a
        L2 = ab.length_squared()
        if L2 < 1e-6:
            continue
        t = max(0.0, min(1.0, (pos - a).dot(ab) / L2))
        p = a + ab * t
        d = (pos - p).length()
        if d < best_d:
            best_d = d
            best_s = _SEGS[i] + (b - a).length() * t
    return best_s, best_d


def clamp_to_trail(pos: pygame.Vector2) -> pygame.Vector2:
    s, d = closest_s(pos)
    if d <= TRAIL_HALF_WIDTH:
        return pos
    p = trail_pos(s)
    off = pos - p
    return p + off.normalize() * TRAIL_HALF_WIDTH


# Стена леса: два ряда деревьев вдоль тропы. Шаг считается ПО ДЛИНЕ САМОЙ СТЕНЫ
# (а не по центральной линии тропы), поэтому на поворотах и разворотах не появляется
# «дыр»: крона ~88 px, шаг 58 px — ряды всегда перекрываются.
_TREE_WALL_ROWS: tuple[tuple[float, float], ...] = (
    (0.0, 68.0),     # внутренний ряд — сразу за кромкой тропы (крона ~88 px: перекрытие ~1.3×)
    (72.0, 190.0),   # редкий второй ряд вглубь — лес не «плоский», щели в стволах закрыты кустами
)


def _wall_polyline(side: float, extra: float = 0.0, step: float = 24.0) -> list[pygame.Vector2]:
    """Ломаная стены деревьев: центральная линия тропы, отодвинутая на константу в сторону `side`."""
    base = TRAIL_HALF_WIDTH + TREE_RADIUS + 6.0 + extra
    out: list[pygame.Vector2] = []
    s_pos = 0.0
    while s_pos <= _TOTAL:
        d = trail_dir(s_pos)
        out.append(trail_pos(s_pos) + pygame.Vector2(-d.y, d.x) * (side * base))
        s_pos += step
    d = trail_dir(_TOTAL)
    out.append(trail_pos(_TOTAL) + pygame.Vector2(-d.y, d.x) * (side * base))
    return out


def _place_along_wall(line: list[pygame.Vector2], spacing: float, jitter: float,
                      trees: list[tuple[pygame.Vector2, int]], seed: int,
                      phase: float = 0.0) -> None:
    """Раскладывает деревья ВДОЛЬ стены с шагом `spacing` по длине самой стены."""
    rng = random.Random(seed)
    if len(line) < 2:
        return
    next_at = spacing * (phase % 1.0) + rng.uniform(0.0, spacing * 0.35)
    walked = 0.0
    for a, b in zip(line, line[1:]):
        seg = b - a
        seg_len = seg.length()
        if seg_len < 1e-6:
            continue
        d = seg / seg_len
        n = pygame.Vector2(-d.y, d.x)
        while next_at <= walked + seg_len:
            t = (next_at - walked) / seg_len
            base = a + seg * t
            off = rng.uniform(-jitter, jitter)
            trees.append((base + n * off, rng.randrange(3)))
            next_at += spacing * rng.uniform(0.86, 1.14)
        walked += seg_len


def _build_end_wall() -> list[tuple[pygame.Vector2, int]]:
    """Глухая стена ЗА концом тропы: дальше дороги нет, и выйти из карты некуда.

    Раньше за финишем был чистый луг — визуально казалось, что можно уйти за край карты.
    Теперь дорога упирается в чащу из трёх рядов деревьев.
    """
    rng = random.Random(20261227)
    trees: list[tuple[pygame.Vector2, int]] = []
    end = trail_pos(_TOTAL)
    d = trail_dir(_TOTAL)
    n = pygame.Vector2(-d.y, d.x)
    for row, (depth, spacing) in enumerate(((74.0, 56.0), (168.0, 62.0), (272.0, 70.0))):
        lat = -760.0 + (row % 2) * spacing * 0.5
        while lat <= 760.0:
            p = end + d * (depth + rng.uniform(-8.0, 8.0)) + n * (lat + rng.uniform(-6.0, 6.0))
            trees.append((p, rng.randrange(3)))
            lat += spacing
    return trees


def _build_entrance_wall() -> list[tuple[pygame.Vector2, int]]:
    """Стена деревьев у входа (южная граница): сплошной ряд + два «устьевых» дерева по краям."""
    rng = random.Random(20261228)
    trees: list[tuple[pygame.Vector2, int]] = []
    for row, (y_base, spacing) in enumerate(((232.0, 56.0), (318.0, 64.0))):
        x = -760.0 + (row % 2) * spacing * 0.5
        while x <= 760.0:
            trees.append((pygame.Vector2(x + rng.uniform(-6.0, 6.0), y_base + rng.uniform(-14.0, 16.0)),
                          rng.randrange(3)))
            x += spacing
    for ex, ey, variant in ((-285.0, 60.0, 1), (285.0, 60.0, 0),      # края устья тропы
                            (-360.0, 135.0, 0), (360.0, 135.0, 1),    # добивают щели по бокам устья
                            (-460.0, 175.0, 2), (460.0, 175.0, 2)):
        trees.append((pygame.Vector2(ex, ey), variant))
    return trees


def _build_trees() -> list[tuple[pygame.Vector2, int]]:
    """Сплошные стены леса по обеим сторонам тропы + глухие вход и финиш.

    Лес полностью «закрыт»: два ряда деревьев вдоль каждой кромки, стена за входом
    и стена за концом тропы. Ни щелей между стволами, ни намёка на край карты.
    """
    trees: list[tuple[pygame.Vector2, int]] = []
    for side in (-1.0, 1.0):
        for row_i, (extra, spacing) in enumerate(_TREE_WALL_ROWS):
            line = _wall_polyline(side, extra)
            _place_along_wall(line, spacing, 6.0, trees,
                              seed=1000 + row_i + (0 if side < 0 else 10), phase=row_i * 0.5)
    trees.extend(_build_end_wall())
    trees.extend(_build_entrance_wall())
    return trees


_TREES = _build_trees()

# Стена леса плотная (два ряда деревьев, ~1 300 штук) — каждый кадр перебирать их все
# и сортировать незачем. Пространственная сетка: в кадр попадают только деревья
# из видимых ячеек (как у луга с цветами), плюс запас на высокие кроны у кромки экрана.
_TREE_CELL = 400.0
_TREE_GRID: dict[tuple[int, int], list[tuple[pygame.Vector2, int]]] = {}
for _tp, _tv in _TREES:
    _TREE_GRID.setdefault((int(math.floor(_tp.x / _TREE_CELL)), int(math.floor(_tp.y / _TREE_CELL))), []).append((_tp, _tv))


def visible_trees(center: pygame.Vector2, half_w: float, half_h: float) -> list[tuple[pygame.Vector2, int]]:
    """Деревья рядом с камерой: только из ячеек, попадающих в кадр (+запас на кроны)."""
    margin = 260.0
    x0 = int(math.floor((center.x - half_w - margin) / _TREE_CELL))
    x1 = int(math.floor((center.x + half_w + margin) / _TREE_CELL))
    y0 = int(math.floor((center.y - half_h - margin) / _TREE_CELL))
    y1 = int(math.floor((center.y + half_h + margin) / _TREE_CELL))
    out: list[tuple[pygame.Vector2, int]] = []
    grid = _TREE_GRID
    for cx in range(x0, x1 + 1):
        for cy in range(y0, y1 + 1):
            cell = grid.get((cx, cy))
            if cell:
                out.extend(cell)
    return out


def _build_bushes() -> list[tuple[pygame.Vector2, int]]:
    """Кусты по обеим сторонам тропы ВНЕ неё (тоже детерминированно) — лес не «лысый»:
    кусты рассаживаются от кромки вглубь, на саму тропу никогда не попадают."""
    rng = random.Random(20261225)
    bushes: list[tuple[pygame.Vector2, int]] = []
    s = 40.0
    while s < _TOTAL - 40.0:
        p = trail_pos(s)
        d = trail_dir(s)
        n = pygame.Vector2(-d.y, d.x)
        side = rng.choice((-1.0, 1.0))
        off = TRAIL_HALF_WIDTH + rng.uniform(26.0, 170.0)
        bushes.append((p + n * (side * off), rng.randrange(3)))
        s += rng.uniform(95.0, 175.0)
    return bushes


_BUSHES = _build_bushes()


def _build_meadow() -> list[dict]:
    """Цветы и трава ВДОЛЬ ТРОПЫ (детерминированно) — лес не «лысый», как в жизни:
    на кромке тропы цветут ромашки/лютики, между деревьями стоят пучки высокой травы.
    На саму утоптанную середину тропы не лезем — там земля и камешки.
    """
    rng = random.Random(20261226)
    items: list[dict] = []
    s = 26.0
    while s < _TOTAL - 26.0:
        p = trail_pos(s)
        d = trail_dir(s)
        n = pygame.Vector2(-d.y, d.x)
        for _ in range(rng.randint(1, 3)):
            side = rng.choice((-1.0, 1.0))
            # Утоптанную середину тропы не засеваем: цветы и трава — у самой кромки и дальше в лес.
            off = rng.uniform(TRAIL_HALF_WIDTH * 0.88, TRAIL_HALF_WIDTH + 250.0)
            pos = p + n * (side * off) + pygame.Vector2(rng.uniform(-28.0, 28.0), rng.uniform(-28.0, 28.0))
            flower = rng.random() < 0.46
            items.append({
                "pos": pos,
                "kind": "flower" if flower else "grass",
                "variant": rng.randrange(10 if flower else 6),   # 5 цветов + отражения / 3 травы + отражения
                "phase": rng.uniform(0.0, math.tau),
            })
        s += rng.uniform(34.0, 58.0)
    return items


_MEADOW = _build_meadow()

_MEADOW_PROPS_CACHE: list | None = None


def _meadow_props() -> list:
    """Пропсы луга леса: цветы/трава из общего пула спрайтов (как на арене и участке).

    Создаются лениво — спрайты должны появиться уже после инициализации pygame.
    """
    global _MEADOW_PROPS_CACHE
    if _MEADOW_PROPS_CACHE is not None:
        return _MEADOW_PROPS_CACHE
    from game.game.arena import Prop, meadow_decor_sprites
    flowers, grass = meadow_decor_sprites()
    props: list = []
    for item in _MEADOW:
        srcs = flowers if item["kind"] == "flower" else grass
        props.append(Prop(item["kind"], item["pos"].x, item["pos"].y,
                          srcs[item["variant"] % len(srcs)],
                          hp=9999, solid=False, radius=8.0, sway_phase=item["phase"]))
    _MEADOW_PROPS_CACHE = props
    return props


def _subdivided_path(step: float) -> list[pygame.Vector2]:
    """Тропа, нарезанная мелкими точками (~step мировых единиц) — гладкий стык без щелей и мерцания."""
    pts = [pygame.Vector2(x, y) for x, y in TRAIL]
    out: list[pygame.Vector2] = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length() // step))
        for i in range(n):
            out.append(a + (b - a) * (i / float(n)))
    out.append(pts[-1])
    return out


_PATH_FINE = _subdivided_path(48.0)


def _trail_pebbles() -> list[tuple[pygame.Vector2, float, int]]:
    """Детерминированные камешки/пятнышки на тропе (seeded, считаются один раз)."""
    import random as _r
    rng = _r.Random(20240607)
    out: list[tuple[pygame.Vector2, float, int]] = []
    s = 24.0
    while s < _TOTAL - 24.0:
        base = trail_pos(s)
        d = trail_dir(s)
        n = pygame.Vector2(-d.y, d.x)
        off = rng.uniform(-TRAIL_HALF_WIDTH * 0.62, TRAIL_HALF_WIDTH * 0.62)
        pos = base + n * off + pygame.Vector2(rng.uniform(-14.0, 14.0), rng.uniform(-14.0, 14.0))
        out.append((pos, rng.uniform(2.2, 6.4), rng.choice((0, 1, 2))))
        s += rng.uniform(34.0, 62.0)
    return out


_TRAIL_PEBBLES = _trail_pebbles()


# ---------------------------------------------------------------------------
# Трава леса — та же запечённая трава, что и у арены (`bake_grass_base`, seed 7777),
# только на прямоугольник, покрывающий всю тропу (+запас под камеру). Печётся один
# раз, дальше грузится из дискового PNG-кэша (та же схема, что у участка дачи).
# ---------------------------------------------------------------------------
_FOREST_GRASS_CACHE_V = 3
_FOREST_MARGIN = 620.0
_GX0 = int(math.floor(min(x for x, _ in TRAIL) - _FOREST_MARGIN))
_GX1 = int(math.ceil(max(x for x, _ in TRAIL) + _FOREST_MARGIN))
_GY0 = int(math.floor(min(y for _, y in TRAIL) - _FOREST_MARGIN))
_GY1 = int(math.ceil(max(y for _, y in TRAIL) + _FOREST_MARGIN))
_GW, _GH = _GX1 - _GX0, _GY1 - _GY0


def _forest_grass_cache_path():
    try:
        from game.core.config import get_data_dir
        return get_data_dir() / f"forest_grass_v{_FOREST_GRASS_CACHE_V}.png"
    except Exception:
        return None


def _load_forest_grass():
    from game.game.arena import _load_png_cache
    return _load_png_cache(_forest_grass_cache_path(), (_GW, _GH))


def _save_forest_grass(surf):
    from game.game.arena import _save_png_cache
    _save_png_cache(_forest_grass_cache_path(), surf)


class ForestChaseScene(BaseScene):
    name = "forest_chase"
    opaque_bg = True

    def __init__(self, app, on_done=None) -> None:
        # Погоня идёт внутри Дня 1 сюжета (переход из StoryDay1Scene) —
        # человекочитаемый заголовок окна вместо имени класса.
        super().__init__(app, title="Сюжет — день 1 • Погоня в лесу", on_back=app.go_main_menu)
        self.esc_to_back = False
        self.on_done = on_done
        self.sergey_sprites = WeakSergeySprites()
        self.camera = Camera(view_radius=520.0)
        # Эмоции-частицы (как у босса в бою) рисуются через камеру этой сцены:
        self.emote_camera = self.camera
        self.pos = pygame.Vector2(0.0, 120.0)
        self.dir = "up"
        self.moving = False
        self.companion_pos = [self.pos + pygame.Vector2(-80, 90), self.pos + pygame.Vector2(80, 90)]
        self.saint_s = SAINT_START_S          # стоящий впереди Святой (далеко в глубине леса)
        self.saint_pos = trail_pos(self.saint_s)
        self.saint_land_t = 0.0
        self.song_t = None                   # None — музыка ещё НЕ играет (погоня не началась)
        self.phase = "approach"              # approach → chase → landed → dialogue → power → done | gone → lost
        self.dialogue = DialogueController(app)
        self.dialogue.suppress_achievements = True
        self.power_t = 0.0
        self.gone_t = 0.0
        self.fade_t = 0.0
        self.intro_fade_t = 0.0              # 0 → INTRO_FADE_DUR: выход из черноты в лес
        self._bg_music_wait = 0.0            # сколько ждём после конца погони перед фоновым треком
        self._power_beat_idx = 0
        self.loss_btn_rects = []
        self.saint_sprite = self._load_saint()
        self.tree_surf = app.assets.tree_surf
        self.pine_surf = getattr(app.assets, "tree_pine_surf", None)
        self._glow_cache: dict[int, pygame.Surface] = {}
        self._tree_scaled: dict[tuple[int, int, int, int], pygame.Surface] = {}  # (variant, zoom-independent size)
        self.anya_surf = getattr(app.assets, "anya_battle", None)
        self._scale_cache: dict[tuple[int, int, int], "pygame.Surface"] = {}
        self._famsul_t = 0.0
        self.takeoff_t = 0.0
        self._song_prev = 0.0
        self._flash = 0.0            # белая вспышка (удары/взлёт/надевание силы)
        self._liftoff_kick = False
        self._particles: list[dict] = []
        self._shockwaves: list[dict] = []
        # Реплики Сергея в погоне — ТА ЖЕ система облачков, что у героев в бою
        # (`game.ui.speech_bubble` + `say`/`_update_bubbles`/`_draw_bubbles`).
        self.bubbles: dict[str, dict] = {}      # speaker -> {text, life, max_life, emotes}
        self._cry_cd = 0.0                      # пауза до следующего крика
        self._last_cry: str | None = None       # не повторяем одну и ту же фразу подряд
        # Пауза (Esc) — единый экран паузы, как в Дне 1 и в основной игре:
        self.paused = False
        self._pause_buttons = []
        self._pause_anim_t = 1.0
        self._pause_anim_dur = 0.24
        self._pause_volume_row = None
        # Цветы и трава вдоль тропы — своим слоем на земле (под деревьями и героями):
        from game.game.arena import MeadowLayer
        self._meadow = MeadowLayer(_meadow_props())
        # Трава леса — та же, что в бою и на участке (bake_grass_base, seed 7777):
        self._grass = _load_forest_grass()
        if self._grass is None:
            from game.game.arena import bake_grass_base
            try:
                self._grass = bake_grass_base(app.assets, _GW, _GH, seed=7777)
                _save_forest_grass(self._grass)
            except Exception:
                self._grass = None

    def _load_saint(self) -> pygame.Surface | None:
        from game.core.config import asset
        p = asset("SAINT-TRIPPLE-T", "SAINT-TRIPPLE-T.png")
        if not p.exists():
            return None
        try:
            s = pygame.image.load(str(p)).convert_alpha()
        except Exception:
            return None
        h = 150
        w = max(1, int(s.get_width() * h / s.get_height()))
        return pygame.transform.smoothscale(s, (w, h))

    # ------------------------------------------------------------------ цикл
    def enter(self) -> None:
        # Пока погони нет — в лесу играет свой фоновый трек (clutterfunk).
        # Трек погони (`Flow x Last Sahur`) заменит его на взлёте Святого.
        try:
            self.app.music.start_forest_music()
        except Exception:
            pass
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        try:
            self.app.music.stop()
        except Exception:
            pass

    def _bindings(self) -> dict:
        from game.core.input_state import make_default_bindings
        return make_default_bindings()

    def _flow_still_playing(self) -> bool:
        """Играет ли ещё трек погони (`Flow x Last Sahur`)?"""
        md = self.app.music
        if self.song_t is None or md.current_track != "sahur" or not md.playing:
            return False
        return self.song_t < TRACK_LEN

    def _update_bg_music(self, dt: float) -> None:
        """Фон леса (`clutterfunk`) по умолчанию, а после погони — через секунду тишины.

        Правила:
          * нет погони и её трек не звучит → через `BG_MUSIC_DELAY` включаем фон;
          * трек погони ещё играет (в том числе если игрок уже заговорил со Святым) →
            ждём его конца и только потом, спустя ту же секунду, включаем фон.
        """
        if self.phase in ("gone", "lost", "fadeout"):
            return      # «проиграли» — тишина остаётся частью сценки
        md = self.app.music
        if self._flow_still_playing():
            self._bg_music_wait = 0.0
            return
        if md.current_track == "forest" and md.playing and not md.paused:
            self._bg_music_wait = 0.0
            return
        self._bg_music_wait += max(0.0, float(dt))
        if self._bg_music_wait >= BG_MUSIC_DELAY:
            self._bg_music_wait = 0.0
            try:
                md.start_forest_music(restart=True)
            except Exception:
                pass

    def _start_takeoff(self) -> None:
        """Святой пробуждается МЕДЛЕННО: поднимается из-за деревьев, снизу, с гулом и блумом."""
        self.phase = "takeoff"
        self.takeoff_t = 0.0
        self.song_t = 0.0
        self._song_prev = 0.0
        self._liftoff_kick = False
        self._flash = 0.0
        self.app.sounds.play_synth("ui_toggle", volume=0.9)
        try:
            self.app.music.start_sahur_music(restart=True)
        except Exception:
            pass
        # Он не выдерживает: первая мольба — сразу, как только Святой оторвался от земли.
        self._cry("Стой, пожалуйста!")

    def _start_chase(self) -> None:
        """Святой взлетел и пустился прочь — начинается погоня."""
        self.phase = "chase"
        self.app.sounds.play_synth("ui_click", volume=0.8)

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self._famsul_t += dt
        if self.paused:
            # Мир заморожен целиком (и таймер песни тоже) — как в Дне 1:
            self._update_pause(dt, inp)
            return
        self.intro_fade_t = min(INTRO_FADE_DUR, self.intro_fade_t + max(0.0, float(dt)))
        if self.song_t is not None and self.phase in ("takeoff", "chase", "landed", "dialogue", "power"):
            self.song_t += dt
        self._update_bg_music(dt)
        self._update_fx(dt)
        if self.dialogue.active:
            self.dialogue.update(dt, inp)
            if self.phase == "dialogue" and not self.dialogue.active:
                self._start_power()
            return
        if inp.esc_pressed() and self.phase not in ("lost", "fadeout"):
            self._open_pause()
            return

        self._update_bubbles(dt)
        if self.phase == "approach":
            self._update_approach(dt, inp)
        elif self.phase == "takeoff":
            self._update_takeoff(dt, inp)
        elif self.phase == "chase":
            self._update_chase(dt, inp)
        elif self.phase == "landed":
            self._update_landed(dt, inp)
        elif self.phase == "gone":
            self.gone_t += dt
            if self.gone_t > 1.8:
                self.phase = "lost"
        elif self.phase == "lost":
            self._update_lost(dt, inp)
        elif self.phase == "power":
            self.power_t += dt
            self._power_beats(self.power_t)
            if self.power_t >= POWER_DUR:
                self.phase = "fadeout"
                self.fade_t = 0.0
        elif self.phase == "fadeout":
            self.fade_t += dt
            if self.fade_t >= FADEOUT_DUR:
                self._finish()

    # ------------------------------------------------------------------
    # Реплики Сергея (облачка) — ТОЧНО та же система, что у героев в бою
    # ------------------------------------------------------------------
    def say(self, who: str, text: str, emotes=None, life: float = 3.2) -> None:
        """Показать облачко реплики над говорящим (как `BattleScene.say`)."""
        self.bubbles[who] = {"text": text, "life": life, "max_life": life, "emotes": list(emotes or [])}

    def _spawn_cry_emotes(self, emotes, count: int = 7) -> None:
        """Эмоции-частицы рядом с Сергеем — как `_spawn_boss_emotes` в бою."""
        names = [e for e in (emotes or []) if e in self.app.assets.emotes]
        if not names:
            names = ["veryscared", "SOshocked"]
        self.app.emote_sys.emit(names, self.pos.x, self.pos.y - 58.0, count=count, spread_x=26,
                                spread_y=10, speed=150, up_bias=-130, life=2.0, scale=0.9,
                                grav=120, world_space=True)

    def _cry(self, text: str | None = None) -> None:
        """Крик Сергея вслед Святому: облачко + эмоции (фраза — из общего пула)."""
        if text is None:
            pool = [t for t, _e in SERGEY_CHASE_CRIES if t != self._last_cry] or \
                   [t for t, _e in SERGEY_CHASE_CRIES]
            text = random.choice(pool)
        emotes = next((e for t, e in SERGEY_CHASE_CRIES if t == text), None)
        self._last_cry = text
        self.say("Сергей", text, emotes, life=3.0)
        self._spawn_cry_emotes(emotes)

    def _update_bubbles(self, dt: float) -> None:
        """Жизнь облачков + редкие крики во время взлёта и погони (как таунты босса)."""
        for k in list(self.bubbles.keys()):
            self.bubbles[k]["life"] -= dt
            if self.bubbles[k]["life"] <= 0:
                del self.bubbles[k]
        self._cry_cd = max(0.0, self._cry_cd - dt)
        if (self.phase in ("takeoff", "chase") and self._cry_cd <= 0.0
                and "Сергей" not in self.bubbles):
            self._cry_cd = random.uniform(4.4, 7.2)
            self._cry()

    def _bubble_obstacles(self) -> list[pygame.Rect]:
        """Запрещённые зоны: верхняя панель погони и подписи (облачко не лезет на интерфейс)."""
        obstacles: list[pygame.Rect] = []
        if self.phase == "chase":
            obstacles.append(pygame.Rect(16, 8, 496, 104))
        return obstacles

    def _draw_bubbles(self, surf: pygame.Surface) -> None:
        """Облачка реплик — тот же `game.ui.speech_bubble`, что рисует реплики в бою."""
        if not self.bubbles:
            return
        cam = self.camera
        font = self.app.fonts.current(13)
        sw, sh = surf.get_size()
        obstacles = self._bubble_obstacles()
        used_rects: list[pygame.Rect] = []
        bottom_lim = sh - 24
        px, py = cam.world_to_screen_xy(self.pos.x, self.pos.y)
        for who in list(self.bubbles.keys()):
            b = self.bubbles[who]
            lines = bubble_lines(font, b["text"])
            bw, bh = bubble_size(font, lines)
            left = px + 46
            if left + bw > sw - 12:
                left = px - 46 - bw
            r = pygame.Rect(int(left), int(py - 138 - bh // 2), bw, bh)
            r.x = max(10, min(sw - bw - 10, r.x))
            r.y = max(104, min(bottom_lim - bh, r.y))
            # Не наезжаем на интерфейс и на другие облачка — тем же перебором, что в бою:
            for _ in range(30):
                hit = None
                for obs in obstacles + used_rects:
                    if r.colliderect(obs):
                        hit = obs
                        break
                if hit is None:
                    break
                cands = [
                    (r.x, hit.top - bh - 6),
                    (r.x, hit.bottom + 6),
                    (hit.left - bw - 6, r.y),
                    (hit.right + 6, r.y),
                ]
                best = []
                for nx, ny in cands:
                    tx = max(10, min(sw - bw - 10, int(nx)))
                    ty = max(104, min(bottom_lim - bh, int(ny)))
                    pen = abs(tx - nx) + abs(ty - ny)
                    d2 = (tx - r.x) ** 2 + (ty - r.y) ** 2
                    best.append((d2 + pen * pen * 4, tx, ty))
                best.sort(key=lambda t: t[0])
                _, tx, ty = best[0]
                if (tx, ty) == (r.x, r.y):
                    r.y = max(104, min(bottom_lim - bh, r.y + 14))
                else:
                    r.x, r.y = tx, ty
            used_rects.append(r.copy())
            draw_bubble(surf, r, who, lines, font)

    def _face_cursor(self, inp) -> None:
        """Сергей поворачивает к КУРСОРУ (как боец, а не по направлению бега)."""
        mx, my = inp.mouse_pos
        wx, wy = self.camera.screen_to_world_xy(mx, my)
        aim = pygame.Vector2(wx - self.pos.x, wy - (self.pos.y - 28.0))
        if aim.length_squared() > 25.0:
            if abs(aim.x) > abs(aim.y) * 1.15:
                self.dir = "right" if aim.x > 0 else "left"
            else:
                self.dir = "down" if aim.y > 0 else "up"

    def _update_approach(self, dt: float, inp) -> None:
        b = self._bindings()
        mv = inp.movement_vector(b)
        self.moving = mv.length_squared() > 0.01
        if self.moving:
            self.pos += mv.normalize() * PLAYER_SPEED * dt
        self._face_cursor(inp)
        self.pos = clamp_to_trail(self.pos)
        self.pos.y = min(self.pos.y, ENTRANCE_CAP_Y)

        # Компаньоны идут следом (по тропе, чуть позади):
        s_self, _ = closest_s(self.pos)
        for i, cp in enumerate(self.companion_pos):
            target_s = max(0.0, s_self - 150.0 - i * 70.0)
            tp = trail_pos(target_s) + pygame.Vector2((-1 if i == 0 else 1) * 70.0, 60.0)
            cp += (tp - cp) * min(1.0, 6.0 * dt)

        # Святой стоит и ждёт на тропе (чуть парит на месте):
        self.saint_pos = trail_pos(self.saint_s)

        # Камера:
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

        # Подошёл близко — Святой МЕДЛЕННО взлетает из-за деревьев (плавная сцена):
        if self.pos.distance_to(self.saint_pos) < SAINT_ENCOUNTER_DIST:
            self._start_takeoff()

    def _move_player(self, dt: float, inp) -> None:
        b = self._bindings()
        mv = inp.movement_vector(b)
        self.moving = mv.length_squared() > 0.01
        if self.moving:
            self.pos += mv.normalize() * PLAYER_SPEED * dt
        self._face_cursor(inp)
        self.pos = clamp_to_trail(self.pos)
        self.pos.y = min(self.pos.y, ENTRANCE_CAP_Y)

    def _follow_companions(self, dt: float) -> None:
        s_self, _ = closest_s(self.pos)
        for i, cp in enumerate(self.companion_pos):
            target_s = max(0.0, s_self - 150.0 - i * 70.0)
            tp = trail_pos(target_s) + pygame.Vector2((-1 if i == 0 else 1) * 70.0, 60.0)
            cp += (tp - cp) * min(1.0, 6.0 * dt)

    def _update_takeoff(self, dt: float, inp) -> None:
        """Взлёт: Святой медленно поднимается из-за деревьев (игрок ещё может бегать).

        Камера во время взлёта смотрит МЕЖДУ Сергеем и Святым — игрок точно видит,
        как тот поднимается, а не стоит у него за спиной."""
        self.takeoff_t += dt
        self._move_player(dt, inp)
        self._follow_companions(dt)
        self.saint_pos = trail_pos(self.saint_s)
        # Кадр на САМОМ Святом чуть снизу: он «высится» в центр кадра, игрок сбегается снизу.
        # Смещение маленькое — иначе макушка Святого уходит за верх кадра (z≈1.23):
        cam_target = self.saint_pos + pygame.Vector2(0.0, 34.0)
        self.camera.center += (cam_target - self.camera.center) * min(1.0, 5.5 * dt)
        # Отрыв от земли — гул + тряска + вспышка + веер частиц:
        if not self._liftoff_kick and self.takeoff_t > 0.85:
            self._liftoff_kick = True
            self.camera.add_shake(7.0, 0.6)
            self._flash = max(self._flash, 0.35)
            self._burst(self.saint_pos, 26, speed=150.0, size=5.0, color="gold")
            self._shockwaves.append({"pos": pygame.Vector2(self.saint_pos), "r": 10.0,
                                     "vr": 640.0, "max_r": 250.0, "width": 22})
        if self.takeoff_t >= TAKEOFF_T:
            self._start_chase()

    def _update_chase(self, dt: float, inp) -> None:
        self._move_player(dt, inp)
        self._follow_companions(dt)

        # Святой летит по тропе, но на 37.730 с от начала песни садится.
        # Никаких поводков и «ожидания»: божество не пятится к игроку и не стоит
        # на месте, пока тот топчется — Святой всегда летит вперёд (стрелка подскажет):
        if self.song_t is not None and self.song_t < LAND_T:
            self.saint_s = min(_TOTAL, self.saint_s + SAINT_SPEED * dt)
            self.saint_pos = trail_pos(self.saint_s)
        else:
            self.saint_pos = trail_pos(self.saint_s)
            self.phase = "landed"
            self.saint_land_t = 0.0
            self._flash = max(self._flash, 0.4)
            self.camera.add_shake(9.0, 0.5)
            self._burst(self.saint_pos, 34, speed=190.0, size=5.5, color="dust")
            self._shockwaves.append({"pos": pygame.Vector2(self.saint_pos), "r": 12.0,
                                     "vr": 430.0, "max_r": 300.0, "width": 22})
            self.app.sounds.play_synth("ui_click", volume=0.8)

        # Удары дропов (по фронту через DROP1_T / DROP2_T):
        if self.song_t is not None:
            if self._song_prev < DROP1_T <= self.song_t:
                self._on_drop(1)
            elif self._song_prev < DROP2_T <= self.song_t:
                self._on_drop(2)
            self._song_prev = self.song_t

        # Камера:
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

    def _on_drop(self, n: int) -> None:
        """Кульминация дропа: тряска, вспышка, волна и фонтан искр."""
        if n == 1:
            self.camera.add_shake(8.0, 0.45)
            self._flash = max(self._flash, 0.5)
            self._burst(self.saint_pos, 26, speed=210.0, size=5.0, color="gold")
            self._shockwaves.append({"pos": pygame.Vector2(self.saint_pos), "r": 10.0,
                                     "vr": 620.0, "max_r": 420.0, "width": 30})
        else:
            self.camera.add_shake(12.0, 0.6)
            self._flash = max(self._flash, 0.7)
            self._burst(self.saint_pos, 44, speed=280.0, size=6.0, color="white")
            self._shockwaves.append({"pos": pygame.Vector2(self.saint_pos), "r": 12.0,
                                     "vr": 780.0, "max_r": 560.0, "width": 36})
        try:
            self.app.sounds.play_synth("ui_toggle", volume=1.0)
        except Exception:
            pass

    def _update_landed(self, dt: float, inp) -> None:
        self._move_player(dt, inp)
        self._follow_companions(dt)

        self.saint_pos = trail_pos(self.saint_s)
        self.camera.center += (self.pos - self.camera.center) * min(1.0, 7.0 * dt)

        # Разговор: рядом и E:
        d = self.pos.distance_to(self.saint_pos)
        if d < SAINT_TALK_DIST and inp.scancode_pressed(pygame.KSCAN_E):
            self.phase = "dialogue"
            # Фон леса включать здесь НЕ надо: если трек погони ещё играет, игра ждёт
            # его конца и только через секунду включает `clutterfunk` (см. `_update_bg_music`).
            self.dialogue.start(SAINT_DIALOGUE, on_complete=lambda info: self._start_power())
            return

        # Песня кончилась? 5 секунд тишины — и Святой улетает:
        if self.song_t is not None and self.song_t > TRACK_LEN + LOSS_GRACE:
            self.phase = "gone"
            self.gone_t = 0.0
            self.app.sounds.play_synth("ui_back", volume=0.9)

    def _update_lost(self, dt: float, inp) -> None:
        # Кнопка «Начать заново» / R / Esc:
        from game.ui.widgets import Button, handle_buttons
        if not getattr(self, "_lost_buttons", None):
            def _retry():
                self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))
            self._lost_buttons = [
                Button((440, 452, 400, 56), "Начать заново", _retry, style="primary", font_size=22, button_id="forest_retry"),
                Button((440, 520, 400, 48), "В главное меню", self.app.go_main_menu, font_size=18, button_id="forest_menu"),
            ]
        handle_buttons(self._lost_buttons, self.app)
        if inp.scancode_pressed(pygame.KSCAN_R):
            self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))
        elif inp.esc_pressed():
            self.app.go_main_menu()

    # ------------------------------------------------------------------ пауза (Esc)
    def _pause_volume(self):
        from game.ui.pause_menu import PauseVolume
        vol = self._pause_volume_row
        if vol is None:
            vol = PauseVolume(self.app)
            self._pause_volume_row = vol
        return vol

    def _open_pause(self) -> None:
        if self.paused:
            return
        self.paused = True
        self._pause_anim_t = 0.0
        self.app.music.pause()

        def _retry():
            self.paused = False
            # Убиваем играющий трек: новая сцена стартует погоню с чистого листа
            # (иначе музыка продолжила бы играть с места паузы поверх тишины).
            self.app.music.stop()
            self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))

        from game.ui.pause_menu import make_pause_buttons
        self._pause_buttons = make_pause_buttons(
            [self._close_pause, _retry, self._open_settings_from_pause, self.app.go_main_menu],
            ["Продолжить  [Esc]", "Начать заново", "Настройки", "В главное меню"],
            ["forest_pause_resume", "forest_pause_restart", "forest_pause_settings", "forest_pause_menu"])
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def _close_pause(self) -> None:
        self.paused = False
        self.app.music.resume()

    def _open_settings_from_pause(self) -> None:
        self.paused = True
        self.app.open_settings_overlay(origin=self)

    def _update_pause(self, dt: float, inp) -> None:
        from game.ui.widgets import handle_buttons
        if inp.esc_pressed():
            self._close_pause()
            return
        self._pause_anim_t = min(self._pause_anim_dur + 1.0, float(getattr(self, "_pause_anim_t", 0.0)) + dt)
        handle_buttons(self._pause_buttons, self.app)
        self._pause_volume().handle()

    def _draw_pause(self, surf: pygame.Surface) -> None:
        from game.ui.pause_menu import draw_pause_overlay
        draw_pause_overlay(surf, self.app, self._pause_buttons, self._pause_volume(),
                           title="ПАУЗА", footnote="Во время паузы время стоит.",
                           anim_t=getattr(self, "_pause_anim_t", 1.0),
                           anim_dur=getattr(self, "_pause_anim_dur", 0.24))

    def _start_power(self) -> None:
        self.phase = "power"
        self.power_t = 0.0
        self._power_beat_idx = 0
        self._flash = max(self._flash, 0.75)
        self.camera.add_shake(11.0, 0.7)
        self._burst(pygame.Vector2(self.pos), 64, speed=340.0, size=6.5, color="gold")
        self._burst(pygame.Vector2(self.pos), 30, speed=220.0, size=5.0, color="white")
        self._shockwaves.append({"pos": pygame.Vector2(self.pos), "r": 14.0,
                                 "vr": 820.0, "max_r": 640.0, "width": 38})
        self.app.sounds.play_synth("ui_toggle", volume=1.0)

    _POWER_BEATS = (0.55, 1.35, 2.15, 2.95, 3.75, 4.5)   # моменты ударных «волн» усиления

    def _power_beats(self, t: float) -> None:
        idx = getattr(self, "_power_beat_idx", 0)
        while idx < len(self._POWER_BEATS) and t >= self._POWER_BEATS[idx]:
            strong = idx % 2 == 1
            self.camera.add_shake(8.5 if strong else 6.0, 0.4)
            self._flash = max(self._flash, 0.42 if strong else 0.28)
            self._burst(pygame.Vector2(self.pos), 34 if strong else 22,
                        speed=380.0 if strong else 280.0, size=6.0 if strong else 5.0,
                        color="white" if strong else "gold")
            self._shockwaves.append({"pos": pygame.Vector2(self.pos),
                                     "r": 16.0, "vr": 900.0 if strong else 720.0,
                                     "max_r": 700.0 if strong else 520.0, "width": 36 if strong else 26})
            try:
                self.app.sounds.play_synth("ui_toggle", volume=0.85)
            except Exception:
                pass
            idx += 1
        self._power_beat_idx = idx

    def _finish(self) -> None:
        # День окончен: затемнение уже сыграло (фаза fadeout) — снимок почти чёрный;
        # новый экран (меню сюжета) плавно проявляется из черноты.
        self.phase = "done"      # терминальная фаза: _finish вызывается строго один раз
        try:
            self.app._begin_scene_transition(1.25, mode="fade")
        except Exception:
            pass
        cb = self.on_done
        self.on_done = None
        if cb is not None:
            cb()
        else:
            self.app.go_main_menu()

    # ------------------------------------------------------------------ эффекты
    def bloom(self) -> float:
        """Интенсивность блума: нарастает к взлёту, пульсирует в погоне, гаснет после посадки."""
        if self.phase == "takeoff":
            t = min(1.0, self.takeoff_t / TAKEOFF_T)
            return 0.55 + 1.35 * (t * t)          # набухает перед отрывом
        if self.song_t is None:
            return 0.0
        t = self.song_t
        pulse = 0.22 + 0.20 * math.sin(t * 6.1)   # дыхание по битам
        if t < DROP1_T:
            return 0.55 + pulse
        if t < DROP2_T:
            return min(1.6, 0.65 + pulse + (t - DROP1_T) / 1.6 * 0.9)
        if t < LAND_T:
            return min(2.35, 1.5 + pulse + (t - DROP2_T) / 3.4 * 0.85)
        if t < LAND_T + 2.4:
            return max(0.0, 1.6 * (1.0 - (t - LAND_T) / 2.4))
        return 0.0

    def _burst(self, origin: pygame.Vector2, n: int, *, speed: float, size: float, color: str) -> None:
        """Фонтан искр/пыли из точки (один залп)."""
        for _ in range(n):
            ang = random.uniform(0.0, math.tau)
            sp = speed * random.uniform(0.4, 1.0)
            life = random.uniform(0.6, 1.4)
            self._particles.append({
                "x": float(origin.x), "y": float(origin.y) - 40.0,
                "vx": math.cos(ang) * sp, "vy": math.sin(ang) * sp * 0.85 - 70.0,
                "life": life, "max_life": life, "size": size * random.uniform(0.6, 1.4),
                "color": color,
            })

    def _spawn_ambient_particles(self, dt: float) -> None:
        """Постоянные искры вокруг Святого в погоне и золотые вокруг Сергея при его усилении."""
        bloom = self.bloom()
        if bloom > 0.55 and self.saint_sprite is not None and self.phase in ("takeoff", "chase", "landed"):
            rate = int(3 + bloom * 6)
            for _ in range(rate):
                self._particles.append({
                    "x": float(self.saint_pos.x + random.uniform(-46.0, 46.0)),
                    "y": float(self.saint_pos.y - 70.0 + random.uniform(-52.0, 52.0)),
                    "vx": random.uniform(-26.0, 26.0), "vy": -random.uniform(50.0, 92.0),
                    "life": 1.15, "max_life": 1.15, "size": random.uniform(3.2, 6.0),
                    "color": "gold",
                })
        if self.phase == "power":
            for _ in range(6):
                self._particles.append({
                    "x": float(self.pos.x + random.uniform(-52.0, 52.0)),
                    "y": float(self.pos.y - 20.0 + random.uniform(-40.0, 10.0)),
                    "vx": random.uniform(-30.0, 30.0), "vy": -random.uniform(80.0, 130.0),
                    "life": 1.3, "max_life": 1.3, "size": random.uniform(2.8, 5.8),
                    "color": "gold",
                })

    def _update_fx(self, dt: float) -> None:
        self._flash = max(0.0, self._flash - dt * 1.9)
        self._spawn_ambient_particles(dt)
        for pt in self._particles:
            pt["x"] += pt["vx"] * dt
            pt["y"] += pt["vy"] * dt
            pt["vy"] += 26.0 * dt
            pt["life"] -= dt
        self._particles = [pt for pt in self._particles if pt["life"] > 0.0][-160:]
        for sw in self._shockwaves:
            sw["r"] += sw["vr"] * dt
            sw["vr"] *= max(0.0, 1.0 - 1.6 * dt)
        self._shockwaves = [sw for sw in self._shockwaves if sw["r"] < sw["max_r"]]

    def _draw_particles(self, surf: pygame.Surface) -> None:
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        cols = {"gold": (255, 226, 140), "white": (255, 252, 238), "dust": (214, 190, 150)}
        for pt in self._particles:
            frac = max(0.0, pt["life"] / pt["max_life"])
            sx, sy = self.camera.world_to_screen_xy(pt["x"], pt["y"])
            r = max(1, int(pt["size"] * z * (0.5 + 0.5 * frac)))
            col = cols.get(pt["color"], (255, 226, 140))
            s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*col, int(235 * frac)), (r + 1, r + 1), r)
            pygame.draw.circle(s, (255, 255, 255, int(200 * frac * frac)), (r + 1, r + 1), max(1, r // 2))
            surf.blit(s, (sx - r - 1, sy - r - 1))

    def _draw_shockwaves(self, surf: pygame.Surface) -> None:
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        sw_, sh_ = surf.get_size()
        remaining = [a for a in self._shockwaves]
        if not remaining:
            return
        layer = pygame.Surface((sw_, sh_), pygame.SRCALPHA)
        for sw in remaining:
            frac = 1.0 - sw["r"] / sw["max_r"]
            sx, sy = self.camera.world_to_screen_xy(sw["pos"].x, sw["pos"].y)
            r = max(2, int(sw["r"] * z))
            alpha = int(165 * frac)
            width = max(2, int(sw["width"] * frac))
            pygame.draw.circle(layer, (255, 240, 190, alpha), (sx, sy), r, width)
        surf.blit(layer, (0, 0))

    def _draw_flash(self, surf: pygame.Surface) -> None:
        if self._flash <= 0.01:
            return
        sw_, sh_ = surf.get_size()
        veil = pygame.Surface((sw_, sh_), pygame.SRCALPHA)
        veil.fill((255, 248, 228, int(118 * self._flash)))
        surf.blit(veil, (0, 0))

    def _glow(self, size: int, alpha: int) -> pygame.Surface:
        key = (size, alpha)
        g = self._glow_cache.get(key)
        if g is None:
            # Яркое ядро → мягкое угасание к краю (радиальный градиент, а не «дырка в центре»):
            g = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            for i in range(size, 0, -2):
                frac = i / float(size)
                a = int(alpha * (1.0 - frac) ** 2.15)
                pygame.draw.circle(g, (255, 244, 186, a), (size, size), i)
            self._glow_cache[key] = g
        return g

    # ------------------------------------------------------------------ отрисовка
    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        cam.setup_surface(surf)
        self._draw_grass(surf)
        self._draw_ground(surf)
        self._meadow.draw(surf, cam, self.time)
        self._draw_actors(surf)
        self._draw_bubbles(surf)
        if self.phase == "lost":
            self._draw_lost(surf, th, fm)
            return
        self._draw_hud(surf, th, fm)
        self._draw_saint_arrow(surf)
        if self.dialogue.active:
            self.dialogue.draw(surf)
        if self.intro_fade_t < INTRO_FADE_DUR:
            # Вышли из дня 1 через «прошёл час» (там экран уже чёрный) — проявляем лес.
            a = int(255 * (1.0 - self.intro_fade_t / INTRO_FADE_DUR))
            if a > 0:
                veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                veil.fill((0, 0, 0, a))
                surf.blit(veil, (0, 0))
        if self.paused:
            self._draw_pause(surf)
        elif self.phase == "fadeout":
            # День кончается — экран уходит в черноту (за ней проявится меню сюжета):
            a = int(255 * min(1.0, self.fade_t / FADEOUT_DUR))
            if a > 0:
                veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                veil.fill((0, 0, 0, a))
                surf.blit(veil, (0, 0))

    def _draw_grass(self, surf: pygame.Surface) -> None:
        """Трава леса — запечённая «как на арене»; под ней — базовый цвет на всякий случай."""
        cam = self.camera
        sw, sh = surf.get_size()
        surf.fill((64, 108, 52))
        g = self._grass
        if g is None:
            return
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        wx0, wy0 = cam.screen_to_world_xy(0, 0)
        wx1, wy1 = cam.screen_to_world_xy(sw, sh)
        wxa, wxb = min(wx0, wx1), max(wx0, wx1)
        wya, wyb = min(wy0, wy1), max(wy0, wy1)
        gx0 = max(0, int(math.floor(wxa - _GX0)))
        gy0 = max(0, int(math.floor(wya - _GY0)))
        gx1 = min(g.get_width(), int(math.ceil(wxb - _GX0)))
        gy1 = min(g.get_height(), int(math.ceil(wyb - _GY0)))
        if gx1 <= gx0 or gy1 <= gy0:
            return
        piece = g.subsurface(pygame.Rect(gx0, gy0, gx1 - gx0, gy1 - gy0))
        ex, ey = cam.world_to_screen_xy(gx0 + _GX0, gy0 + _GY0)
        dw, dh = max(1, int(math.ceil(piece.get_width() * z))), max(1, int(math.ceil(piece.get_height() * z)))
        if (dw, dh) != piece.get_size():
            piece = pygame.transform.scale(piece, (dw, dh))
        surf.blit(piece, (ex, ey))

    def _stroke_path(self, surf: pygame.Surface, pts: list[tuple[int, int]],
                     ww: int, color, margin: float, sw: int, sh: int) -> None:
        """Один слой тропы: линии + круглые стыки — непрерывная полоса без щелей и мерцания."""
        if len(pts) < 2:
            return
        r = max(1, ww // 2)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if max(ax, bx) < -margin or min(ax, bx) > sw + margin:
                continue
            if max(ay, by) < -margin or min(ay, by) > sh + margin:
                continue
            pygame.draw.line(surf, color, (ax, ay), (bx, by), ww)
        for (sx, sy) in pts:
            if -margin < sx < sw + margin and -margin < sy < sh + margin:
                pygame.draw.circle(surf, color, (sx, sy), r)

    def _draw_ground(self, surf: pygame.Surface) -> None:
        """Тропа: мягкий тёмный кант, земля, светлая сердцевина, камешки (всё seeded — кадр в кадр стабильно)."""
        cam = self.camera
        sw, sh = surf.get_size()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        w = max(6, int(TRAIL_HALF_WIDTH * 2 * z))
        margin = float(w) + 40.0
        pts = [cam.world_to_screen_xy(p.x, p.y) for p in _PATH_FINE]
        self._stroke_path(surf, pts, w + int(30 * z), (77, 61, 40), margin, sw, sh)   # мягкий кант
        self._stroke_path(surf, pts, w, (104, 84, 58), margin, sw, sh)                # земля
        self._stroke_path(surf, pts, max(3, int(w * 0.72)), (126, 104, 72), margin, sw, sh)
        self._stroke_path(surf, pts, max(2, int(w * 0.17)), (141, 120, 84), margin, sw, sh)  # светлая сердцевина
        # Камешки и пятнышки (детерминированные):
        for pos, r, shade in _TRAIL_PEBBLES:
            sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
            rr = max(1, int(r * z))
            if sx < -20 or sx > sw + 20 or sy < -20 or sy > sh + 20:
                continue
            col = ((88, 72, 50), (140, 120, 88), (97, 81, 56))[shade]
            pygame.draw.circle(surf, col, (sx, sy), rr)

    _SHADOW_CACHE: dict = {}

    @classmethod
    def _shadow(cls, surf: pygame.Surface, sx: int, sy: int, w: int, h: int) -> None:
        """Мягкая эллиптическая тень на земле (кэшируем спрайт)."""
        key = (w, h)
        sh_ = cls._SHADOW_CACHE.get(key)
        if sh_ is None:
            sh_ = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_, (18, 32, 16, 92), (0, 0, w, h))
            cls._SHADOW_CACHE[key] = sh_
        surf.blit(sh_, (sx - w // 2, sy - h // 2 - 2))

    def _blit_tree(self, surf: pygame.Surface, pos: pygame.Vector2, variant: int,
                   z: float, sw: int, sh: int) -> None:
        cam = self.camera
        surf_ = self.pine_surf if (variant == 1 and self.pine_surf is not None) else self.tree_surf
        if surf_ is None:
            return
        w = max(1, int(surf_.get_width() * z))
        h = max(1, int(surf_.get_height() * z))
        sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
        # sy — «ноги» дерева; низ картинки на sy, верх на sy - h:
        if sx + w // 2 < -20 or sx - w // 2 > sw + 20:
            return
        if sy < -20 or sy - h > sh + 20:
            return
        self._shadow(surf, sx, sy, int(90 * z), int(22 * z))
        key = ("tree", variant, w, h)
        img = self._tree_scaled.get(key)
        if img is None:
            img = pygame.transform.smoothscale(surf_, (w, h))
            if len(self._tree_scaled) < 32:
                self._tree_scaled[key] = img
        surf.blit(img, (sx - w // 2, sy - h))

    def _blit_bush(self, surf: pygame.Surface, pos: pygame.Vector2, variant: int,
                   z: float, sw: int, sh: int) -> None:
        """Куст в лесу, как на участке (процедурные спрайты ArenaWorld)."""
        cam = self.camera
        bush_surfs = getattr(self.app.assets, "bush_surfs", None) or []
        if not bush_surfs:
            return
        src = bush_surfs[variant % len(bush_surfs)]
        w = max(1, int(src.get_width() * z))
        h = max(1, int(src.get_height() * z))
        sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
        if sx + w // 2 < -20 or sx - w // 2 > sw + 20:
            return
        if sy < -20 or sy - h > sh + 20:
            return
        self._shadow(surf, sx, sy, int(74 * z), int(18 * z))
        key = ("bush", variant, w, h)
        img = self._tree_scaled.get(key)
        if img is None:
            img = pygame.transform.smoothscale(src, (w, h))
            if len(self._tree_scaled) < 32:
                self._tree_scaled[key] = img
        surf.blit(img, (sx - w // 2, sy - h))

    def _draw_godrays(self, surf: pygame.Surface, cx: int, cy: int, z: float,
                      alpha_frac: float = 1.0, rays: int = 12) -> None:
        """Лучи света из точки (аддитивно на отдельном слое — мягкие, без непрозрачных линий)."""
        alpha = int(64 * alpha_frac)
        if alpha <= 2:
            return
        sw_, sh_ = surf.get_size()
        layer = pygame.Surface((sw_, sh_), pygame.SRCALPHA)
        for k in range(rays):
            ang = (k / rays) * math.tau + self.time * 0.6
            ln = int((120 + 45 * math.sin(self.time * 2.3 + k * 1.7)) * z)
            ex = cx + int(math.cos(ang) * ln)
            ey = cy + int(math.sin(ang) * ln)
            pygame.draw.line(layer, (255, 244, 190, alpha), (cx, cy), (ex, ey), max(2, int(3 * z)))
            pygame.draw.circle(layer, (255, 246, 205, alpha), (ex, ey), max(2, int(4 * z)))
        surf.blit(layer, (0, 0))

    def _scaled(self, src: "pygame.Surface", w: int, h: int) -> "pygame.Surface":
        key = (id(src), w, h)
        cached = self._scale_cache.get(key)
        if cached is not None:
            return cached
        img = pygame.transform.smoothscale(src, (w, h))
        if len(self._scale_cache) > 24:
            self._scale_cache.clear()
        self._scale_cache[key] = img
        return img

    def _draw_companion(self, surf: pygame.Surface, cp: pygame.Vector2, idx: int, z: float) -> None:
        """Аня и Фам Суль (настоящие спрайты компаньонов, не димас!)."""
        cx, cy = self.camera.world_to_screen_xy(cp.x, cp.y)
        if idx == 0 and self.anya_surf is not None:
            iw, ih = max(1, int(self.anya_surf.get_width() * z)), max(1, int(self.anya_surf.get_height() * z))
            surf.blit(self._scaled(self.anya_surf, iw, ih), (cx - iw // 2, cy - ih))
            return
        im = self.app.assets.famsul_sprite_frame(self._famsul_t + idx)
        iw, ih = max(1, int(im.get_width() * z)), max(1, int(im.get_height() * z))
        surf.blit(self._scaled(im, iw, ih), (cx - iw // 2, cy - ih))

    def _draw_actors(self, surf: pygame.Surface) -> None:
        cam = self.camera
        bloom = self.bloom()
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        sw, sh = surf.get_size()

        # Все объекты мира — ОДНИМ y-sorted проходом (деревья «дальше» рисуются раньше):
        drawables: list[tuple[float, str, object]] = []
        half_w = (sw * 0.5) / z + 40.0
        half_h = (sh * 0.5) / z + 40.0
        for pos, variant in visible_trees(cam.center, half_w, half_h):
            drawables.append((pos.y, "tree", (pos, variant)))
        for pos, variant in _BUSHES:
            drawables.append((pos.y, "bush", (pos, variant)))
        for i, cp in enumerate(self.companion_pos):
            drawables.append((cp.y, "comp", i))
        drawables.append((self.pos.y, "player", None))
        if self.saint_sprite is not None:
            drawables.append((self.saint_pos.y, "saint", None))
        drawables.sort(key=lambda item: item[0])

        for _y, kind, payload in drawables:
            if kind == "tree":
                pos, variant = payload
                self._blit_tree(surf, pos, variant, z, sw, sh)
            elif kind == "bush":
                pos, variant = payload
                self._blit_bush(surf, pos, variant, z, sw, sh)
            elif kind == "comp":
                i = payload
                cp = self.companion_pos[i]
                cx, cy = cam.world_to_screen_xy(cp.x, cp.y)
                if -80 < cx < sw + 80 and -80 < cy < sh + 80:
                    self._shadow(surf, cx, cy, int(64 * z), int(17 * z))
                    self._draw_companion(surf, cp, i, z)
            elif kind == "player":
                px, py = cam.world_to_screen_xy(self.pos.x, self.pos.y)
                self._shadow(surf, px, py, int(50 * z), int(14 * z))
                if self._sergey_strong_now():
                    self._draw_sergey_strong(surf, px, py, z)
                else:
                    sprite = self.sergey_sprites.sprite(self.dir, self.moving, self.time)
                    surf.blit(sprite, (px - sprite.get_width() // 2, py - sprite.get_height()))
            elif kind == "saint":
                self._draw_saint(surf, z, bloom)

        # Колонна силы на Сергее — поверх мира, под частицами:
        if self.phase == "power":
            px, py = cam.world_to_screen_xy(self.pos.x, self.pos.y)
            self._draw_power(surf, px, py)

        # Частицы и ударные волны — поверх мира (аддитивно):
        self._draw_shockwaves(surf)
        self._draw_particles(surf)
        self._draw_flash(surf)

    def _sergey_strong_now(self) -> bool:
        """Сергей в СИЛЬНОЙ форме — только в финале леса: Святой Сахур усилил его,
        и в последние POWER_TRANSFORM_TAIL (2) секунды фазы power слабый спрайт
        трансформируется в боевую форму (стикер из assets/sergey, как в бою).
        В fadeout трансформация уже завершена — сильный остаётся до конца Дня 1.
        Во всех остальных фазах (подход/погоня/посадка/диалог) Сергей слабый."""
        if self.phase == "fadeout":
            return True
        return self.phase == "power" and self.power_t >= POWER_DUR - POWER_TRANSFORM_TAIL

    def _draw_sergey_strong(self, surf: pygame.Surface, px: int, py: int, z: float) -> None:
        """Сильная форма Сергея в лесу: обычный боевой стикер (assets/sergey)."""
        im0 = strong_sergey_surface(self.app)
        if im0 is None:  # стикеры не загрузились — откат на слабый лист
            sprite = self.sergey_sprites.sprite(self.dir, self.moving, self.time)
            surf.blit(sprite, (px - sprite.get_width() // 2, py - sprite.get_height()))
            return
        bob = math.sin(self.time * 5.0) * 1.5 * z
        w = max(1, int(round(im0.get_width() * z)))
        h = max(1, int(round(im0.get_height() * z)))
        im = pygame.transform.smoothscale(im0, (w, h)) if (w, h) != im0.get_size() else im0
        surf.blit(im, (int(round(px - w / 2)), int(round(py - h + bob))))

    def _draw_saint(self, surf: pygame.Surface, z: float, bloom: float) -> None:
        cam = self.camera
        sx, sy0 = cam.world_to_screen_xy(self.saint_pos.x, self.saint_pos.y)
        bob = math.sin(self.time * 1.6) * 14.0

        # --- Взлёт: медленно поднимается из-за деревьев, снизу, с гулом ---
        if self.phase == "takeoff":
            t = self.takeoff_t
            rise_k = min(1.0, t / 2.05)
            ease = 1.0 - (1.0 - rise_k) ** 3                    # ease-out: быстрый отрыв, плавный подъём
            side_off = (1.0 - min(1.0, t / 1.15)) ** 2 * 118.0  # выплывает из-за правой стены деревьев
            sx = sx + int(side_off)
            lift = int(ease * 66.0 * z)    # подъём в кадре: камера смотрит на Святого снизу-вполоборота
            scale = 0.55 + 0.5 * ease
            alpha = int(255 * min(1.0, t / 0.6))
            h = max(1, int(self.saint_sprite.get_height() * z * scale))
            w = max(1, int(self.saint_sprite.get_width() * z * scale))
            sy = sy0 - lift
            img = pygame.transform.smoothscale(self.saint_sprite, (w, h))
            img.set_alpha(alpha)
            # Порыв ветра на старте — тёмный след пыли у земли:
            dust = self._glow(int(74 * z * (1.0 - ease * 0.5)), 46)
            surf.blit(dust, (sx - dust.get_width() // 2, sy0 - dust.get_height() // 2 - 14),
                      )
            # Мощный нимб и лучи, нарастающие к отрыву (он буквально божество!):
            glow_r = int((96 + 108 * ease) * z)
            glow = self._glow(glow_r, int(150 + 66 * ease))
            surf.blit(glow, (sx - glow.get_width() // 2, sy - h // 2 - glow.get_height() // 2),
                      )
            self._draw_godrays(surf, sx, sy - h // 2, z, alpha_frac=min(1.0, ease * 1.25))
            surf.blit(img, (sx - w // 2, sy - h))
            return

        if self.phase in ("landed", "dialogue", "power", "gone", "lost"):
            bob = 0.0
        gone_frac = 0.0
        sy = sy0
        if self.phase in ("gone", "lost"):
            gone_frac = min(1.0, self.gone_t / 1.8)
            sy = int(sy0 - gone_frac * 620.0)
            bloom = max(0.0, bloom * (1.0 - gone_frac))
        w = max(1, int(self.saint_sprite.get_width() * z * (1.0 - 0.55 * gone_frac)))
        h = max(1, int(self.saint_sprite.get_height() * z * (1.0 - 0.55 * gone_frac)))
        img = pygame.transform.smoothscale(self.saint_sprite, (w, h))
        if gone_frac > 0.0:
            img.set_alpha(int(255 * (1.0 - gone_frac)))
        if self.phase not in ("gone", "lost"):
            self._shadow(surf, sx, sy0, int(110 * z), int(26 * z))
        if bloom > 0.01:
            pul = 1.0 + 0.22 * math.sin(self.time * 5.3)
            # Блума МНОГО: он буквально божество, а не светлячок:
            glow_r = int((150 + 86 * pul) * z * (0.72 + 0.55 * min(1.9, bloom)))
            glow = self._glow(glow_r, int(min(235, 95 + 88 * bloom)))
            surf.blit(glow, (sx - glow.get_width() // 2, sy - h // 2 + int(bob) - glow.get_height() // 2),
                      )
            self._draw_godrays(surf, sx, sy - h // 2 + int(bob), z, alpha_frac=min(1.0, bloom / 1.45))
        surf.blit(img, (sx - w // 2, sy - h + int(bob)))

    def _draw_power(self, surf: pygame.Surface, px: int, py: int) -> None:
        """Пробуждение Сахура: колонна света на Сергее, вращающийся веер лучей, ореолы над компаньонами.

        5 секунд чистого эпика: двойная колонна (тёплая внешняя + белое ядро), большой ореол,
        вращающийся веер из 18 лучей, два пульсирующих кольца под/над Сергеем и жаркие искры.
        """
        t = min(1.0, self.power_t / POWER_DUR)
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        sw, sh = surf.get_size()
        pulse = 0.72 + 0.28 * math.sin(self.time * 7.3)
        surge = 0.75 + 0.25 * math.sin(self.time * 2.1)          # «дыхание» колонны
        ease = 1.0 - (1.0 - t) ** 2
        grow = min(1.0, t / 0.18)                                # резкий разгон в начале
        fade = 1.0 if t < 0.82 else max(0.0, 1.0 - (t - 0.82) / 0.18)   # мягкий хвост в конце
        strength = ease * fade * grow

        # Внешняя тёплая колонна (градиент альфы к краям, аддитивно):
        beam_w = int((210 + 150 * surge) * z * (0.55 + 0.7 * strength) * pulse)
        beam = pygame.Surface((max(2, beam_w), sh), pygame.SRCALPHA)
        half = max(1, beam_w // 2)
        for i in range(half):
            frac = 1.0 - i / float(half)
            a = int(150 * frac * frac * pulse * strength)
            pygame.draw.line(beam, (255, 226, 150, a), (i, 0), (i, sh))
            pygame.draw.line(beam, (255, 226, 150, a), (beam_w - 1 - i, 0), (beam_w - 1 - i, sh))
        surf.blit(beam, (px - half, 0))
        # Белое ядро колонны:
        core_w = max(2, int(beam_w * 0.38))
        core = pygame.Surface((core_w, sh), pygame.SRCALPHA)
        chalf = max(1, core_w // 2)
        for i in range(chalf):
            frac = 1.0 - i / float(chalf)
            a = int(210 * frac * frac * pulse * strength)
            pygame.draw.line(core, (255, 252, 238, a), (i, 0), (i, sh))
            pygame.draw.line(core, (255, 252, 238, a), (core_w - 1 - i, 0), (core_w - 1 - i, sh))
        surf.blit(core, (px - core_w // 2, 0))

        # Подземное свечение + ореол над головой (умеренные размеры: без «блинчиков» на пол-экрана):
        ground = self._glow(int((66 + 44 * pulse) * z * (0.5 + 0.6 * strength)), 150)
        surf.blit(ground, (px - ground.get_width() // 2, py - ground.get_height() // 2))
        halo = self._glow(int((88 + 50 * pulse) * z * (0.5 + 0.65 * strength)), 185)
        surf.blit(halo, (px - halo.get_width() // 2, py - int(158 * z) - halo.get_height() // 2))
        # Внутреннее «божественное» ядро ореола:
        core_halo = self._glow(int((36 + 18 * pulse) * z), 225)
        surf.blit(core_halo, (px - core_halo.get_width() // 2, py - int(158 * z) - core_halo.get_height() // 2))

        # Вращающийся веер из 18 лучей (аддитивно), два радиуса:
        rays_layer = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for k in range(18):
            ang = (k / 18.0) * math.tau + self.time * 1.35
            ln = (190 + 85 * math.sin(self.time * 3.1 + k * 1.7)) * z * (0.35 + 0.75 * strength)
            ex = px + int(math.cos(ang) * ln)
            ey = py - int(72 * z) + int(math.sin(ang) * ln * 0.70)
            w_ray = max(2, int(5 * z * (1.0 + 0.4 * math.sin(self.time * 5.0 + k))))
            pygame.draw.line(rays_layer, (255, 250, 205, 110), (px, py - int(72 * z)), (ex, ey), w_ray)
        # Быстрый тонкий веер вдвое быстрее — «перегрев»:
        for k in range(10):
            ang = (k / 10.0) * math.tau - self.time * 2.6 + 0.31
            ln = (120 + 60 * math.sin(self.time * 4.4 + k * 2.3)) * z * strength
            ex = px + int(math.cos(ang) * ln)
            ey = py - int(72 * z) + int(math.sin(ang) * ln * 0.70)
            pygame.draw.line(rays_layer, (255, 255, 244, 84), (px, py - int(72 * z)), (ex, ey), max(1, int(2 * z)))
        surf.blit(rays_layer, (0, 0))

        # Два пульсирующих световых кольца у ног (внешнее и внутреннее):
        for ring_i, (base_r, amp, w_mult) in enumerate(((112.0, 34.0, 1.0), (64.0, 22.0, 0.7))):
            rr = int((base_r + amp * math.sin(self.time * 4.2 + ring_i * 1.5)) * z * (0.4 + 0.8 * strength))
            ring = pygame.Surface((rr * 2 + 8, max(6, int(rr * 0.52))), pygame.SRCALPHA)
            pygame.draw.ellipse(ring, (255, 238, 170, int(105 * strength * (1.0 - 0.35 * ring_i))),
                                ring.get_rect(), max(2, int(4 * w_mult * z)))
            surf.blit(ring, (px - ring.get_width() // 2, py - ring.get_height() // 2))

        # Луч сверхъестественного света сверху (вертикальный столб до небес):
        if strength > 0.12:
            sky = pygame.Surface((max(2, int(90 * z * strength)), int(py * 0.72)), pygame.SRCALPHA)
            for i in range(sky.get_width() // 2):
                frac = 1.0 - i / float(sky.get_width() // 2)
                a = int(120 * frac * frac * pulse * strength)
                pygame.draw.line(sky, (255, 248, 220, a), (i, 0), (i, sky.get_height()))
                pygame.draw.line(sky, (255, 248, 220, a), (sky.get_width() - 1 - i, 0), (sky.get_width() - 1 - i, sky.get_height()))
            surf.blit(sky, (px - sky.get_width() // 2, 0))

        # Компаньоны — тёплые ореолы:
        for i, cp in enumerate(self.companion_pos):
            sx, sy = self.camera.world_to_screen_xy(cp.x, cp.y)
            r = int((60 + 76 * pulse) * z * (0.5 + 0.6 * strength))
            glow = self._glow(max(4, r), 165)
            surf.blit(glow, (sx - glow.get_width() // 2, sy - r - int(6 * z)))

    def _song_left(self) -> float:
        if self.song_t is None:
            return TRACK_LEN
        return max(0.0, TRACK_LEN - self.song_t)

    def _draw_saint_arrow(self, surf: pygame.Surface) -> None:
        """Edge-стрелка к Святому. ТОЛЬКО во время реальной погони (и пока он ждёт на земле),
        не в approach/takeoff — иначе стрелка «Сахур» висит ещё до старта погони."""
        if self.phase not in ("chase", "landed"):
            return
        cam = self.camera
        sw, sh = surf.get_size()
        sx, sy = cam.world_to_screen_xy(self.saint_pos.x, self.saint_pos.y)
        if 0 <= sx < sw and 0 <= sy < sh:
            return
        cx, cy = sw / 2.0, sh / 2.0
        d = pygame.Vector2(sx - cx, sy - cy)
        if d.length_squared() < 1e-6:
            return
        d = d.normalize()
        edge = pygame.Vector2(cx + d.x * (sw / 2.0 - 110), cy + d.y * (sh / 2.0 - 110))
        ang = math.degrees(math.atan2(-d.y, d.x))
        arrow = pygame.Surface((36, 36), pygame.SRCALPHA)
        pygame.draw.polygon(arrow, (255, 232, 96), [(32, 18), (8, 4), (8, 32)])
        arrow = pygame.transform.rotate(arrow, ang)
        surf.blit(arrow, (int(edge.x - arrow.get_width() / 2), int(edge.y - arrow.get_height() / 2)))
        fm = self.app.fonts
        draw_text(surf, fm.current(12, bold=True), "Святой Сахур", (int(edge.x), int(edge.y) + 22),
                  (255, 232, 96), anchor="midtop", outline=3)

    def _draw_hud(self, surf: pygame.Surface, th: dict, fm) -> None:
        sw = surf.get_width()
        # В approach/takeoff интерфейс ПУСТОЙ: ни подсказок, ни спойлеров — просто лес.
        if self.phase == "chase":
            panel = pygame.Rect(24, 16, 480, 96)
            draw_round_panel(surf, panel, fill=th["panel"], border=(255, 232, 96), radius=12, width=2, shadow=True)
            draw_text(surf, fm.current(15, bold=True), "Иди за Святым Тун Тун Тун Сахуром!", (40, 26), (255, 232, 96))
            draw_text(surf, fm.current(12), "WASD — движение. Не отставай!", (40, 50), th["muted"])
            # Полоса трека (не зацикливаем — время погони тикает):
            rem = self._song_left()
            bw, bh = 440, 7
            bx, by = 40, 74
            pygame.draw.rect(surf, (40, 46, 70), (bx, by, bw, bh), border_radius=3)
            if TRACK_LEN > 0:
                pygame.draw.rect(surf, (120, 224, 255), (bx, by, int(bw * rem / TRACK_LEN), bh), border_radius=3)
        elif self.phase == "landed":
            draw_text(surf, fm.current(24, bold=True), "Святой Сахур сел на землю!", (sw // 2, 34),
                      (255, 240, 160), anchor="midtop", shadow=True)
            d = self.pos.distance_to(self.saint_pos)
            if d < SAINT_TALK_DIST:
                draw_text(surf, fm.current(19, bold=True), "E — поговорить", (sw // 2, 66),
                          (170, 255, 190), anchor="midtop", shadow=True)
            else:
                draw_text(surf, fm.current(16), "Подойди ближе", (sw // 2, 68),
                          (232, 238, 252), anchor="midtop", shadow=True)
            # После конца песни — мигающий отсчёт до улёта:
            if self.song_t is not None and self.song_t > TRACK_LEN:
                left = max(0.0, TRACK_LEN + LOSS_GRACE - self.song_t)
                blink = int(self.time * 3) % 2 == 0
                col = (255, 120, 120) if blink else (255, 190, 190)
                draw_text(surf, fm.current(26, bold=True), f"Святой Сахур улетит через {left:.0f}…", (sw // 2, 100),
                          col, anchor="midtop", shadow=True)
        elif self.phase == "power":
            draw_text(surf, fm.current(28, bold=True), "СИЛА!", (sw // 2, 60),
                      (255, 250, 190), anchor="midtop", shadow=True)

    def _draw_lost(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Проигрыш: Святой улетел — день проигран."""
        sw, sh = surf.get_size()
        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((24, 10, 12, 165))
        surf.blit(veil, (0, 0))
        draw_text(surf, fm.current(34, bold=True), "Святой Сахур улетел…", (sw // 2, 292), (255, 210, 210), anchor="center", shadow=True)
        draw_text(surf, fm.current(16), "Ты не успел поговорить с ним вовремя.", (sw // 2, 330), (236, 220, 226), anchor="center", shadow=True)
        from game.ui.widgets import draw_buttons
        draw_buttons(surf, getattr(self, "_lost_buttons", []) or [], self.app)

