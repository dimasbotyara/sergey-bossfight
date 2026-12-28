# -*- coding: utf-8 -*-
"""Строитель карты Дня 3 «Подвал больницы» (`assets/maps/Локация_Дня_3.json`).

Это АВТОРИНГ карты (данные), а не игровой код: карта собирается из тайлов
kenney_1-bit-pack (colored_packed.png) и сохраняется в формате редактора
(version 3). Игра читает её через `game.map_editor.normalize_map` и проигрывает
сценой `game.game.day3.StoryDay3Scene`.

Что получается:
  * огромный подвал-комплекс (200×200 тайлов = 6400×6400 px) из отделов:
    реанимация → палаты → склад → кухня → катакомбы → библиотека → тюрьма →
    лабиринт → шахта с рельсами → гараж → магазин → ВЫХОД;
  * змеевидные коридоры (путь до выхода ~5-10 минут ходьбы);
  * замёрзшие жители (тайлы entity-*) стоят неподвижно в палатах/отделах;
  * редкие зелья и монеты разбросаны по комнатам и тупикам;
  * диалоги димаса ботяры (триггеры dialog) и магазин Алексея Навального.

Запуск:  python tools/build_day3_map.py
Детерминирован (фиксированный seed) — повторный запуск даёт тот же файл.
"""
from __future__ import annotations

import json
import random
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "maps" / "Локация_Дня_3.json"

W, H = 200, 200
SEED = 20261228

# ---------------------------------------------------------------------------
# Тайлы (номера из assets/kenney_1-bit-pack/tile_definitions.json)
# ---------------------------------------------------------------------------
F_DARK = 0        # default-floor
F_BRICK = 16      # floor-bricks
F_DECOR = 17      # floor-decorative
F_ROCK = 2        # floor-rocks
F_LEAF = 1        # floor-with-leaves
F_GRASS = 5       # floor-grass1
F_CARPET_R = 3    # floor-round-carpet
F_CARPET_S = 4    # floor-square-carpet
F_LINE = 13       # floor-with-line-on-right
F_RAIL_V = 245    # rails-vertical
F_RAIL_T = 246    # rails-turn
F_RAIL_F = 247    # rails-fork
F_WATER = 253     # water-full-tile (непроходим)
F_SHORE_L = 254   # water-shore-from-left

W_BRICK = 843     # кирпичная стена (светлая)
W_BRICK2 = 844    # кирпич с «окном»
W_BRICK3 = 845    # кирпич с колоннами
W_BRICK4 = 846    # кирпич с арками
W_RED = 847       # красный кирпич (катакомбы)
W_RED2 = 848      # красный кирпич 2
W_PRISON = 638    # стена с тюремным окном
W_DECOR = 637     # decorative-wall

D_CLOSED = 444    # door
D_WINDOW = 445    # door-with-window
D_OPEN = 447      # door-open
D_IRON = 199      # iron-fence-door
D_IRON_OPEN = 200 # iron-fence-door-open
D_WOOD = 150      # wooden-fence-door
D_WOOD_OPEN = 151 # wooden-fence-door-open
D_DECOR = 495     # decorative-wall-door
D_DECOR_OPEN = 498

# Замёрзшие жители (entity-*, твёрдые)
E_HUMAN = 25
E_HUMAN_SPEAR = 26
E_KNIGHT = 28
E_MAGICIAN = 24
E_FARMER = 74
E_CITIZEN = 76
E_KILLER = 77
E_DIVER = 174
E_KING = 175
E_QUEEN = 176
E_SKELETON = 225
E_SKELETON_BIG = 323
E_GHOST = 320
E_GHOST2 = 321
E_GHOST3 = 322

# Мебель/декор (твёрдый)
BARREL = 650
CHEST = 302
VASE = 241
FURNACE = 243
SIGN = 244
BOOKSHELF = 299
BOOKSHELF2 = 346
BOOKSHELF_SKULL = 347
CLOSET = 348
SINK = 354
STOOL = 393
TABLE = 394
TABLE_LONG1 = 395
TABLE_LONG2 = 396
BED = 397
BED_LONG1 = 398
BED_LONG2 = 399
STOVE2 = 403
STOVE4 = 404
TOILET = 502
COFFIN = 686
LUCKYBOX = 23
LUCKYBOX2 = 72
IRON_BARS = 152
CART = 652
CAR = 43
TANK = 991
TRUCK1 = 943
TRUCK2 = 944
CHESS = 170
DEADBUSH = 104
TREE = 49
CACTUS = 55

# Иконки/декор (НЕ твёрдые)
TORCH1 = 189
TORCH2 = 190
TORCH3 = 191
ARROW = 612
EXCL = 672
QUEST = 674
BONE = 620
SKULL = 577
DINOSKULL = 621
WEB = 737
FLOORROCKS = 103
BRIDGE = 202
BRIDGE2 = 251
SPIKES = 22
LADDER = 70
BOOK = 290
BOOK2 = 291
BRIEFCASE = 292
MEAT = 817
CHEESE = 818
FISH = 866
APPLE = 915
PEAR = 916
BREAD = 390
MAP = 767
SCROLL = 768
SCROLL2 = 769
WARNING = 1064
NUCLEAR = 1069
BAMBOO = 1013
SWORD = 130
PISTOL = 478
MP5 = 481
BOMB = 486
CROWN = 141
HAT = 143
HAT2 = 144
DUCK = 368
CHICKEN = 369
COW = 370
DOG = 372
CAT = 373
BUCKET = 194
SHOVEL = 287
PICKAXE = 288
HAMMER = 380
AXE = 383
NECKLACE = 386
HEART_ICON = 529
KEY_GOLD = 571
LOCK = 539
HOURGLASS = 627
MUSIC_ICON = 823
HOME = 825
TOWER = 933
CASTLE = 936
BUBBLES = 574
RUBBER_DUCK = 368

# Тайлы, которые делают клетку непроходимой (tile_solid).
SOLID_TILES = {
    E_HUMAN, E_HUMAN_SPEAR, E_KNIGHT, E_MAGICIAN, E_FARMER, E_CITIZEN, E_KILLER,
    E_DIVER, E_KING, E_QUEEN, E_SKELETON, E_SKELETON_BIG, E_GHOST, E_GHOST2, E_GHOST3,
    BARREL, CHEST, VASE, FURNACE, SIGN, BOOKSHELF, BOOKSHELF2, BOOKSHELF_SKULL,
    CLOSET, SINK, STOOL, TABLE, TABLE_LONG1, TABLE_LONG2, BED, BED_LONG1, BED_LONG2,
    STOVE2, STOVE4, TOILET, COFFIN, LUCKYBOX, LUCKYBOX2, IRON_BARS, CART, CAR,
    TANK, TRUCK1, TRUCK2, CHESS, DEADBUSH, TREE, CACTUS, F_WATER,
}

PLAYER = "димас ботяра"
NAVALNIY = "Алексей Навальный"


class Builder:
    def __init__(self) -> None:
        self.rng = random.Random(SEED)
        # слои: 0 пол, 1 стены, 2 декор
        self.floor = [[-1] * W for _ in range(H)]
        self.wall = [[W_BRICK] * W for _ in range(H)]
        self.decor = [[-1] * W for _ in range(H)]
        self.collision = [[1] * W for _ in range(H)]
        self.tile_solid: dict[str, bool] = {}
        self.potions: list[dict] = []
        self.coins: list[dict] = []
        self.triggers: list[dict] = []
        self.navalniy: list[dict] = []
        self.exit: dict | None = None
        self.spawn = {"x": 10, "y": 98}

    # -- низкоуровневое ---------------------------------------------------
    def _in(self, x: int, y: int) -> bool:
        return 0 <= x < W and 0 <= y < H

    def carve(self, x: int, y: int, floor: int = F_DARK) -> None:
        """Сделать клетку проходимой (пол), убрать стену."""
        if not self._in(x, y):
            return
        self.floor[y][x] = floor
        self.wall[y][x] = -1
        self.collision[y][x] = 0

    def fill(self, x0: int, y0: int, x1: int, y1: int, floor: int = F_DARK) -> None:
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                self.carve(x, y, floor)

    def wall_rect(self, x0: int, y0: int, x1: int, y1: int, tile: int = W_BRICK) -> None:
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                if self._in(x, y):
                    self.wall[y][x] = tile
                    self.floor[y][x] = -1
                    self.collision[y][x] = 1

    def deco(self, x: int, y: int, tile: int) -> None:
        if self._in(x, y):
            self.decor[y][x] = tile
            if tile in SOLID_TILES:
                self.tile_solid[str(tile)] = True

    def door(self, x: int, y: int, tile: int = D_OPEN) -> None:
        """Дверь на проходимой клетке (не блокирует)."""
        self.deco(x, y, tile)

    def room(self, x0: int, y0: int, x1: int, y1: int, floor: int = F_DARK) -> None:
        self.fill(x0, y0, x1, y1, floor)

    def hcorr(self, x0: int, x1: int, y: int, width: int = 2, floor: int = F_BRICK) -> None:
        for yy in range(y, y + width):
            self.fill(min(x0, x1), yy, max(x0, x1), yy, floor)

    def vcorr(self, y0: int, y1: int, x: int, width: int = 2, floor: int = F_BRICK) -> None:
        for xx in range(x, x + width):
            self.fill(xx, min(y0, y1), xx, max(y0, y1), floor)

    def serpentine_h(self, x0: int, x1: int, y: int, *, amp: int = 3, runs: int = 3,
                     width: int = 2, floor: int = F_BRICK) -> tuple[int, int]:
        """Змейка по горизонтали: несколько параллельных пробежек на y, y+amp, …,
        соединённых стыками через край. Возвращает (выход_x, выход_y).

        Вход — левый конец первой пробежки (x0, y). При нечётном `runs` выход —
        правый конец последней пробежки (x1, y+(runs-1)*amp). Между пробежками
        остаётся стена (amp-width), поэтому сквозных коротких путей нет."""
        ys = [y + i * amp for i in range(runs)]
        for yy in ys:
            self.hcorr(x0, x1, yy, width, floor)
        for i in range(runs - 1):
            if i % 2 == 0:
                self.vcorr(ys[i], ys[i + 1], x1 - 1, width, floor)   # стык справа
            else:
                self.vcorr(ys[i], ys[i + 1], x0, width, floor)       # стык слева
        ex = x1 if runs % 2 == 1 else x0
        ey = ys[-1]
        return ex, ey

    def serpentine_v(self, x: int, y0: int, y1: int, *, amp: int = 3, runs: int = 3,
                     width: int = 2, floor: int = F_BRICK) -> tuple[int, int]:
        """Змейка по вертикали: пробежки на x, x+amp, … от y0 к y1.
        Возвращает (выход_x, выход_y). Вход — верх первого столбца (x, y0).
        При нечётном `runs` выход — низ последнего столбца (x+(runs-1)*amp, y1)."""
        xs = [x + i * amp for i in range(runs)]
        for xx in xs:
            self.vcorr(y0, y1, xx, width, floor)
        for i in range(runs - 1):
            if i % 2 == 0:
                self.hcorr(xs[i], xs[i + 1], y1 - 1, width, floor)   # стык снизу
            else:
                self.hcorr(xs[i], xs[i + 1], y0, width, floor)       # стык сверху
        ex = xs[-1]
        ey = y1 if runs % 2 == 1 else y0
        return ex, ey

    # -- содержимое -------------------------------------------------------
    def potion(self, x: int, y: int, kind: str = "heart") -> None:
        self.potions.append({"kind": kind, "x": x, "y": y})

    def coin(self, x: int, y: int, value: int = 5) -> None:
        self.coins.append({"x": x, "y": y, "value": value})

    def trigger(self, x: int, y: int, w: int = 1, h: int = 1, *, ttype: str = "dialog",
                once: bool = True, activate: str = "enter", lines=None, after: str = "",
                target: str = "", tx: int = 0, ty: int = 0, mode: str = "famsul",
                file: str = "", loop: bool = True, stop_on_other: bool = False) -> None:
        t = {"type": ttype, "x": x, "y": y, "w": w, "h": h,
             "once": once, "activate": activate}
        if ttype == "dialog" and lines:
            t["lines"] = lines
        if after:
            t["after"] = after
        if ttype == "teleport":
            t["target"] = target
            t["tx"] = tx
            t["ty"] = ty
        if ttype == "battle":
            t["mode"] = mode
        if ttype in ("sound", "music"):
            t["file"] = file
            t["loop"] = loop
            t["stop_on_other"] = stop_on_other
        self.triggers.append(t)

    def say(self, who: str, text: str, *, think: bool = False, portrait: str = "",
            mood: str = "") -> dict:
        line = {"name": who, "portrait": portrait, "text": text}
        if think:
            line["think"] = True
        if mood:
            line["mood"] = mood
        return line

    def player_say(self, text: str, *, think: bool = True) -> dict:
        return self.say(PLAYER, text, think=think, portrait="@player")

    def torch_wall(self, x: int, y: int) -> None:
        """Факел на стене (рядом с проходимой клеткой)."""
        self.deco(x, y, self.rng.choice([TORCH1, TORCH2, TORCH3]))


def build() -> Builder:
    b = Builder()
    rng = b.rng

    # =====================================================================
    # A. РЕАНИМАЦИЯ (спавн) — запад, середина
    # =====================================================================
    b.room(3, 90, 17, 106, F_BRICK)
    b.wall_rect(3, 90, 17, 90, W_BRICK2)   # северная стена с «окнами»
    # кровати, тумбочки, умывальники
    for i, by in enumerate((92, 96, 100, 104)):
        b.deco(5, by, BED)
        b.deco(6, by, BED_LONG1)
        b.deco(7, by, BED_LONG2)
        b.deco(9, by, STOOL)
    b.deco(14, 92, SINK)
    b.deco(15, 92, SINK)
    b.deco(14, 104, CLOSET)
    b.deco(15, 104, CLOSET)
    b.deco(11, 95, TABLE)
    b.deco(12, 95, VASE)
    # замёрзшие «врачи» и «пациент»
    b.deco(13, 98, E_CITIZEN)
    b.deco(13, 101, E_CITIZEN)
    b.deco(5, 98, E_HUMAN)
    # факелы
    for tx in (4, 8, 12, 16):
        b.torch_wall(tx, 90)
    # спавн и вступительный диалог
    b.spawn = {"x": 10, "y": 98}
    b.trigger(9, 97, 3, 3, once=True, lines=[
        b.player_say("(тяжело... голова гудит... где я?)"),
        b.player_say("Я... очнулся. В подвале. Свой подвал превратился в целую больницу?!"),
        b.player_say("Сколько лет прошло? Стены, палаты, коридоры... я вырос в ЦЕЛЫЙ КОМПЛЕКС."),
        b.player_say("(а все вокруг замерли, будто время остановилось...)"),
        b.player_say("Значит, выход где-то в конце. Надо идти."),
    ])
    # дверь на СЕВЕР: отсюда начинается длинный обход-змейка к палатам
    b.door(10, 90, D_WINDOW)

    # =====================================================================
    # ДЛИННЫЙ ОБХОД A → B: змейка по пустому северо-западу (x10-54, y8-76).
    # Игрок из реанимации уходит на север, петляет по катакомбам и возвращается
    # к палатам с севера — это и есть «минут 5-10 ходьбы».
    # =====================================================================
    b.vcorr(76, 90, 10, width=2, floor=F_BRICK)        # A (север) → змейка
    xs = list(range(8, 60, 3))                          # 8,11,…,59 (18 столбцов)
    for xx in xs:
        b.vcorr(4, 76, xx, width=2, floor=F_BRICK)
    for i in range(len(xs) - 1):
        if i % 2 == 0:
            b.hcorr(xs[i], xs[i + 1], 4, width=2, floor=F_BRICK)    # стык сверху
        else:
            b.hcorr(xs[i], xs[i + 1], 76, width=2, floor=F_BRICK)   # стык снизу
    b.vcorr(76, 80, 59, width=2, floor=F_BRICK)        # змейка → B (север)
    # лут в обходе (зелья/монеты — не твёрдые, коридор не блокируют)
    b.potion(14, 40, "heart")
    b.potion(30, 60, "speed")
    b.potion(47, 20, "rainbow")
    b.coin(22, 20, 10)
    b.coin(46, 50, 15)
    b.coin(35, 8, 10)
    for tx in (10, 25, 40, 55):
        b.torch_wall(tx, 4)
    b.deco(10, 82, ARROW)
    b.deco(59, 78, ARROW)

    # =====================================================================
    # B. ПАЛАТЫ — сетка маленьких палат вокруг центрального коридора
    # =====================================================================
    b.room(30, 80, 62, 116, F_BRICK)
    # центральный коридор по y=98
    b.hcorr(30, 62, 97, width=3, floor=F_LINE)
    # палаты: ряды комнат севернее и южнее коридора
    def ward_room(x0, y0, x1, y1, *, patient=True):
        b.room(x0, y0, x1, y1, F_BRICK)
        b.deco(x0 + 1, y0 + 1, BED)
        b.deco(x0 + 2, y0 + 1, BED_LONG1)
        b.deco(x0 + 3, y0 + 1, BED_LONG2)
        b.deco(x1 - 1, y1 - 1, STOOL)
        if patient:
            b.deco(x0 + 2, y1 - 1, E_HUMAN if rng.random() < 0.6 else E_CITIZEN)
        b.torch_wall(x0 + 1, y0)
        # дверь в коридор
        b.door((x0 + x1) // 2, y1 if y0 > 97 else y0, D_CLOSED)

    # северный ряд палат (y 82..95)
    for i in range(4):
        x0 = 32 + i * 8
        ward_room(x0, 82, x0 + 6, 95)
    # южный ряд палат (y 101..114)
    for i in range(4):
        x0 = 32 + i * 8
        ward_room(x0, 101, x0 + 6, 114)
    # стены-перегородки между палатами уже есть (не высечены)
    # лут в палатах
    b.potion(35, 92, "heart")
    b.potion(51, 92, "potion")
    b.coin(38, 90, 10)
    b.coin(54, 90, 10)
    b.potion(35, 108, "speed")
    b.coin(46, 108, 15)
    b.potion(58, 108, "heart")
    # диалог в палатах
    b.trigger(44, 96, 4, 5, once=True, lines=[
        b.player_say("(палаты... пациенты лежат, но не дышат. Все замерли.)"),
        b.player_say("Они даже не двигаются. Будто кто-то нажал пуск на всю больницу... и потом стоп."),
    ])
    # выход из B на восток — в ЦЕНТРАЛЬНЫЙ КОРИДОРНЫЙ ХОЛЛ (обход к складу)
    b.fill(60, 107, 62, 110, F_BRICK)
    b.hcorr(62, 66, 108, width=2, floor=F_BRICK)
    b.deco(63, 108, ARROW)

    # =====================================================================
    # N. ЦЕНТРАЛЬНЫЙ КОРИДОРНЫЙ ХОЛЛ — длинная змейка B → C
    # Семь рядов коридоров с комнатами-кабинетами между ними.
    # =====================================================================
    c_x0, c_y0, c_x1, c_y1 = 66, 46, 104, 122
    c_rows = [108, 100, 92, 84, 76, 68, 60]
    for ry in c_rows:
        b.hcorr(c_x0, 102, ry, width=2, floor=F_LINE)
    for i in range(len(c_rows) - 1):
        if i % 2 == 0:
            b.vcorr(c_rows[i], c_rows[i + 1], 101, width=2, floor=F_LINE)  # стык справа
        else:
            b.vcorr(c_rows[i], c_rows[i + 1], c_x0, width=2, floor=F_LINE)  # стык слева
    # кабинеты между рядами (нижняя клетка ряда остаётся стеной)
    for ry in c_rows:
        for i in range(4):
            cx = c_x0 + 2 + i * 9
            b.room(cx, ry + 2, cx + 7, ry + 6, F_DECOR)
            b.deco(cx + 1, ry + 3, TABLE)
            b.deco(cx + 2, ry + 3, STOOL)
            b.deco(cx + 5, ry + 3, BOOKSHELF)
            b.deco(cx + 6, ry + 5, E_CITIZEN if i % 2 else E_HUMAN)
            b.torch_wall(cx + 1, ry + 2)
            b.door(cx + 3, ry + 2, D_CLOSED)
            if rng.random() < 0.5:
                b.potion(cx + 2, ry + 5, rng.choice(["heart", "potion", "speed", "rainbow"]))
            if rng.random() < 0.5:
                b.coin(cx + 6, ry + 2, rng.choice([5, 10, 15]))
    b.deco(72, 96, E_MAGICIAN)
    b.deco(94, 64, E_CITIZEN)
    # выход из холла на юг — в склад C
    b.vcorr(52, 60, 102, width=2, floor=F_LINE)
    b.hcorr(102, 106, 52, width=2, floor=F_BRICK)
    b.vcorr(52, 124, 106, width=2, floor=F_BRICK)
    b.hcorr(64, 106, 124, width=2, floor=F_BRICK)
    b.fill(60, 124, 64, 130, F_BRICK)      # дверной проём в склад (не в библиотеку!)
    b.deco(104, 52, ARROW)
    b.deco(106, 120, ARROW)
    b.deco(66, 124, ARROW)
    b.trigger(74, 84, 8, 8, once=True, lines=[
        b.player_say("(центральный холл. кабинеты, стеллажи, тишина.)"),
        b.player_say("До склада ещё далеко. Но стрелка есть — идём."),
    ])

    # =====================================================================
    # C. СКЛАД — запад-юг
    # =====================================================================
    b.room(34, 128, 64, 156, F_DECOR)
    # стеллажи из бочек/сундуков/ящиков
    for i in range(6):
        b.deco(37 + i * 4, 131, BARREL)
        b.deco(38 + i * 4, 131, CHEST)
        b.deco(37 + i * 4, 135, LUCKYBOX)
        b.deco(38 + i * 4, 135, LUCKYBOX2)
    for i in range(5):
        b.deco(37 + i * 5, 150, CART)
        b.deco(39 + i * 5, 150, BARREL)
    b.deco(60, 131, FURNACE)
    b.deco(61, 131, FURNACE)
    # замёрзшие грузчики
    b.deco(45, 140, E_FARMER)
    b.deco(52, 144, E_FARMER)
    b.deco(40, 146, E_CITIZEN)
    # лут склада (в т.ч. редкие зелья в дальнем углу)
    b.potion(60, 153, "rainbow")
    b.potion(62, 153, "vlad")
    b.coin(58, 152, 20)
    b.coin(36, 153, 10)
    b.potion(48, 133, "heart")
    b.trigger(46, 138, 4, 6, once=True, lines=[
        b.player_say("(склад. ящики, бочки, тележки — и всё не двигается.)"),
        b.player_say("Похоже, тут завалились с припасами. Заберу что полезное."),
    ])
    # западный выход в D
    b.fill(30, 142, 34, 145, F_BRICK)
    b.door(33, 143, D_WOOD)
    b.deco(31, 143, ARROW)

    # =====================================================================
    # D. КУХНЯ / СТОЛОВАЯ — запад, юга склада
    # =====================================================================
    b.room(8, 132, 30, 160, F_DECOR)
    # обеденные столы со стульями
    for i in range(3):
        ty = 138 + i * 7
        b.deco(12, ty, TABLE_LONG1)
        b.deco(13, ty, TABLE_LONG2)
        b.deco(14, ty, TABLE_LONG1)
        b.deco(15, ty, TABLE_LONG2)
        b.deco(11, ty - 1, STOOL)
        b.deco(11, ty + 1, STOOL)
        b.deco(16, ty - 1, STOOL)
        b.deco(16, ty + 1, STOOL)
    # плиты и раковины у северной стены
    b.deco(10, 134, STOVE4)
    b.deco(11, 134, STOVE4)
    b.deco(14, 134, STOVE2)
    b.deco(18, 134, SINK)
    b.deco(19, 134, SINK)
    # еда на столах
    b.deco(13, 138, MEAT)
    b.deco(14, 145, CHEESE)
    b.deco(13, 152, FISH)
    b.deco(14, 152, BREAD)
    b.deco(12, 145, APPLE)
    # замёрзшие повара
    b.deco(22, 136, E_KILLER)
    b.deco(26, 140, E_CITIZEN)
    b.deco(22, 150, E_FARMER)
    # кладовка (маленькая комната) с редким зельем
    b.room(8, 154, 13, 159, F_BRICK)
    b.door(12, 153, D_CLOSED)
    b.potion(10, 157, "teleport")
    b.coin(11, 157, 15)
    b.trigger(16, 144, 6, 8, once=True, lines=[
        b.player_say("(столовая. повара застыли у плит, еда на столах.)"),
        b.player_say("Жрать, конечно, не хочется... но зелья тут точно есть."),
    ])
    # южный выход в E
    b.vcorr(160, 168, 16, width=2, floor=F_BRICK)
    b.deco(16, 160, ARROW)

    # =====================================================================
    # E. КАТАКОМБЫ — красный кирпич, каменная земля, склепы
    # =====================================================================
    b.room(6, 164, 50, 196, F_ROCK)
    # перекрасить стены катакомб в красный кирпич по периметру
    for x in range(6, 51):
        b.wall_rect(x, 164, x, 164, W_RED)
        b.wall_rect(x, 196, x, 196, W_RED)
    for y in range(164, 197):
        b.wall_rect(6, y, 6, y, W_RED)
        b.wall_rect(50, y, 50, y, W_RED)
    # дверь из кухни D: прорезаем северную стену катакомб на горлышке (x16-17)
    b.fill(16, 164, 17, 164, F_ROCK)
    b.door(16, 164, D_IRON)
    b.door(17, 164, D_IRON)
    # погребальные камеры (сетка комнат) с гробами/скелетами/призраками
    cam_coords = []
    for cy in range(168, 192, 8):
        for cx in range(10, 46, 9):
            b.room(cx, cy, cx + 6, cy + 5, F_ROCK)
            b.wall_rect(cx, cy, cx + 6, cy, W_RED2)
            b.deco(cx + 2, cy + 2, COFFIN)
            b.deco(cx + 4, cy + 3, COFFIN if rng.random() < 0.5 else E_SKELETON)
            if rng.random() < 0.5:
                b.deco(cx + 1, cy + 4, E_SKELETON_BIG)
            if rng.random() < 0.4:
                b.deco(cx + 5, cy + 1, E_GHOST)
            b.deco(cx + 3, cy + 4, BONE)
            b.deco(cx + 5, cy + 4, SKULL)
            b.deco(cx, cy, WEB)
            cam_coords.append((cx, cy))
            # дверь камеры наружу
            b.door(cx + 3, cy + 5, D_IRON)
            # лут в камере
            if rng.random() < 0.5:
                b.potion(cx + 1, cy + 1, rng.choice(["heart", "poison", "potion"]))
            if rng.random() < 0.6:
                b.coin(cx + 4, cy + 1, rng.choice([5, 10, 15]))
    # редкие зелья в дальних камерах
    b.potion(12, 188, "rainbow")
    b.potion(42, 188, "speed")
    b.coin(16, 190, 20)
    b.coin(38, 190, 20)
    b.deco(26, 180, DINOSKULL)
    b.deco(28, 180, SKULL)
    b.trigger(16, 170, 8, 8, once=True, lines=[
        b.player_say("(катакомбы. красный кирпич, гробы, кости... и призраки, которые тоже замерли.)"),
        b.player_say("Тут даже скелеты не двигаются. Мурашки по коже... хотя кожи тут и нет."),
    ])
    # восточный выход из E → на север-восток в F (БИБЛИОТЕКА).
    # ВАЖНО: идём по x=66 (восточнее склада C, x34-64), иначе коридор
    # проходит сквозь C и даёт короткий путь B→C→F в обход кухни и катакомб.
    b.fill(48, 178, 50, 182, F_ROCK)
    b.hcorr(50, 66, 179, width=2, floor=F_BRICK)    # из E на восток к x66
    b.vcorr(162, 179, 66, width=2, floor=F_BRICK)   # на север к югу библиотеки
    b.deco(49, 179, ARROW)
    b.deco(66, 170, ARROW)

    # =====================================================================
    # F. БИБЛИОТЕКА / АРХИВ — центр-юг
    # =====================================================================
    b.room(66, 128, 98, 162, F_DECOR)
    # стеллажи-ряды
    for row in range(4):
        sy = 133 + row * 7
        for sx in range(69, 95, 3):
            b.deco(sx, sy, BOOKSHELF if row % 2 == 0 else BOOKSHELF2)
            b.deco(sx, sy + 1, BOOKSHELF_SKULL if row == 3 else BOOKSHELF)
    # читальные столы
    for i in range(3):
        b.deco(72 + i * 8, 156, TABLE)
        b.deco(73 + i * 8, 156, STOOL)
        b.deco(71 + i * 8, 156, STOOL)
    b.deco(88, 156, CHESS)
    # архив: свитки, карты, книги
    b.deco(94, 132, BRIEFCASE)
    b.deco(95, 132, MAP)
    b.deco(94, 136, SCROLL)
    b.deco(95, 136, SCROLL2)
    b.deco(90, 158, BOOK)
    b.deco(91, 158, BOOK2)
    # замёрзкие «библиотекари»
    b.deco(68, 130, E_CITIZEN)
    b.deco(96, 130, E_MAGICIAN)
    b.deco(68, 158, E_CITIZEN)
    # лут
    b.potion(96, 158, "rainbow")
    b.potion(70, 140, "potion")
    b.coin(92, 140, 15)
    b.coin(76, 156, 10)
    b.potion(84, 148, "heart")
    b.trigger(78, 144, 8, 8, once=True, lines=[
        b.player_say("(библиотека. стеллажи до потолка, книги, свитки.)"),
        b.player_say("Тут бы я почитал, да язык всё сломал. Идём дальше."),
    ])
    # выход из F на юго-восток — в ЮГО-ВОСТОЧНОЕ ОТДЕЛЕНИЕ (длинный обход к тюрьме)
    b.hcorr(98, 100, 144, width=2, floor=F_BRICK)
    b.vcorr(144, 170, 100, width=2, floor=F_BRICK)
    b.deco(99, 144, ARROW)
    b.deco(100, 168, ARROW)

    # =====================================================================
    # L. ЮГО-ВОСТОЧНОЕ ОТДЕЛЕНИЕ — палаты-ряд, вынужденная змейка F → G
    # Пять рядов палат; стыки чередуются по концам, поэтому обойти нельзя.
    # =====================================================================
    se_x0, se_y0, se_x1, se_y1 = 96, 166, 158, 198
    se_rows = [168, 174, 180, 186, 192]
    for ry in se_rows:
        b.hcorr(se_x0, 152, ry, width=2, floor=F_LINE)
    for i in range(len(se_rows) - 1):
        if i % 2 == 0:
            b.vcorr(se_rows[i], se_rows[i + 1], 151, width=2, floor=F_LINE)  # стык справа
        else:
            b.vcorr(se_rows[i], se_rows[i + 1], se_x0, width=2, floor=F_LINE)  # стык слева
    # палаты между рядами (нижняя клетка ряда остаётся стеной — сквозных путей нет)
    for ry in se_rows:
        for i in range(7):
            cx = se_x0 + 2 + i * 8
            b.room(cx, ry + 2, cx + 6, ry + 4, F_BRICK)
            b.deco(cx + 1, ry + 3, BED)
            b.deco(cx + 2, ry + 3, BED_LONG1)
            b.deco(cx + 4, ry + 4, STOOL)
            b.deco(cx + 5, ry + 4, E_HUMAN if i % 2 else E_CITIZEN)
            b.torch_wall(cx + 1, ry + 2)
            b.door(cx + 3, ry + 2, D_CLOSED)
            if rng.random() < 0.55:
                b.potion(cx + 2, ry + 4, rng.choice(["heart", "potion", "speed", "poison", "rainbow"]))
            if rng.random() < 0.5:
                b.coin(cx + 5, ry + 2, rng.choice([5, 10, 15]))
    # замёрзшие «палатные сестры»
    b.deco(104, 176, E_CITIZEN)
    b.deco(136, 188, E_CITIZEN)
    b.deco(120, 170, E_HUMAN)
    # выход из отделения на север — в тюрьму G
    b.hcorr(152, 156, 192, width=2, floor=F_LINE)
    b.vcorr(150, 192, 156, width=2, floor=F_LINE)
    b.hcorr(140, 156, 150, width=2, floor=F_BRICK)
    b.fill(138, 149, 141, 152, F_BRICK)      # дверной проём в тюрьму
    b.deco(156, 154, ARROW)
    b.deco(142, 150, ARROW)
    b.trigger(110, 176, 8, 8, once=True, lines=[
        b.player_say("(юго-восточное отделение. палаты, палаты, палаты...)"),
        b.player_say("Тут столько же палат, сколько во всей остальной больнице. Идём."),
    ])

    # =====================================================================
    # G. ТЮРЬМА — тюремные стены, решётки, камеры
    # =====================================================================
    b.room(108, 126, 140, 162, F_BRICK)
    # перекрасить стены в тюремные
    for x in range(108, 141):
        b.wall_rect(x, 126, x, 126, W_PRISON)
        b.wall_rect(x, 162, x, 162, W_PRISON)
    for y in range(126, 163):
        b.wall_rect(108, y, 108, y, W_PRISON)
        b.wall_rect(140, y, 140, y, W_PRISON)
    # дверной проём из ЮГО-ВОСТОЧНОГО ОТДЕЛЕНИЯ (L) — режем восточную стену тюрьмы
    b.fill(138, 149, 141, 152, F_BRICK)
    # центральный коридор
    b.hcorr(108, 140, 143, width=3, floor=F_LINE)
    # камеры с обеих сторон
    for i in range(4):
        cx = 111 + i * 7
        # северные камеры
        b.room(cx, 129, cx + 5, 141, F_BRICK)
        b.deco(cx + 1, 130, IRON_BARS)
        b.deco(cx + 3, 130, IRON_BARS)
        b.deco(cx + 2, 138, E_KILLER if i % 2 == 0 else E_HUMAN_SPEAR)
        b.door(cx + 2, 141, D_IRON)
        # южные камеры
        b.room(cx, 146, cx + 5, 158, F_BRICK)
        b.deco(cx + 1, 157, IRON_BARS)
        b.deco(cx + 3, 157, IRON_BARS)
        b.deco(cx + 2, 148, E_SKELETON if i % 2 == 0 else E_KILLER)
        b.door(cx + 2, 146, D_IRON)
    # редкое зелье в дальней камере
    b.potion(134, 132, "vlad")
    b.coin(135, 154, 20)
    b.potion(118, 154, "heart")
    b.deco(124, 130, WARNING)
    b.deco(124, 158, NUCLEAR)
    b.trigger(124, 143, 4, 5, once=True, lines=[
        b.player_say("(тюрьма. камеры, решётки, запертые... но надзирателей нет.)"),
        b.player_say("Заключённые тоже замерли. Даже тут время остановилось."),
    ])
    # северный выход в H (лабиринт)
    b.vcorr(118, 126, 123, width=2, floor=F_BRICK)
    b.deco(123, 126, ARROW)

    # =====================================================================
    # H. ЛАБИРИНТ — центр-восток, настоящий лабиринт
    # (идеальный лабиринт, алгоритм «рекурсивный возврат»)
    # =====================================================================
    maze_x0, maze_y0, maze_x1, maze_y1 = 110, 76, 154, 116
    # НЕ высечь весь прямоугольник: лабиринт сам прорежет клетки и проходы,
    # оставляя стены между ними (иначе получится открытая зала, а не лабиринт).
    # генерируем идеальный лабиринт (recursive backtracker) на нечётной сетке
    cells = {}
    for gy in range(maze_y0 + 1, maze_y1, 2):
        for gx in range(maze_x0 + 1, maze_x1, 2):
            cells[(gx, gy)] = True
            b.carve(gx, gy, F_DARK)
    stack = [next(iter(cells))]
    visited = set(stack)
    while stack:
        cx, cy = stack[-1]
        nbrs = []
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            nx, ny = cx + dx, cy + dy
            if (nx, ny) in cells and (nx, ny) not in visited:
                nbrs.append((nx, ny, dx, dy))
        if not nbrs:
            stack.pop()
            continue
        nx, ny, dx, dy = rng.choice(nbrs)
        b.carve(cx + dx // 2, cy + dy // 2, F_DARK)  # проходим стену между
        visited.add((nx, ny))
        stack.append((nx, ny))
    # вход в лабиринт с юга (из G) и выход на север (в I)
    for yy in range(113, 119):
        b.carve(124, yy, F_DARK)
    b.vcorr(118, 126, 123, width=2, floor=F_BRICK)   # стык с коридором из G
    # выход: проходим вверх от лабиринта прямо к шахте (y=74 — низ I)
    b.vcorr(74, 81, 130, width=2, floor=F_BRICK)
    b.deco(130, 78, ARROW)
    # лут в тупиках лабиринта
    for (gx, gy) in cells:
        # тупик = только один проходимый сосед
        open_nbrs = 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if b.collision[gy + dy][gx + dx] == 0:
                open_nbrs += 1
        if open_nbrs == 1 and rng.random() < 0.5:
            b.potion(gx, gy, rng.choice(["heart", "speed", "potion", "poison"]))
            if rng.random() < 0.5:
                b.coin(gx, gy, rng.choice([5, 10, 15]))
    b.deco(130, maze_y0, ARROW)
    b.trigger(124, maze_y1 - 2, 2, 3, once=True, lines=[
        b.player_say("(лабиринт. коридоры уводят в тупики.)"),
        b.player_say("Запомню дорогу... или нет. В конце концов, выход один."),
    ])

    # =====================================================================
    # I. ШАХТА С РЕЛЬСАМИ — восток-север
    # =====================================================================
    b.room(128, 40, 170, 74, F_ROCK)
    # рельсы: главная линия по y=56, ответвления
    b.hcorr(130, 168, 56, width=1, floor=F_RAIL_V)
    for x in range(131, 168):
        b.deco(x, 56, F_RAIL_V if x % 2 == 0 else F_RAIL_T)
    b.vcorr(44, 56, 150, width=1, floor=F_RAIL_V)
    b.vcorr(56, 70, 160, width=1, floor=F_RAIL_V)
    b.deco(150, 50, CART)
    b.deco(160, 64, CART)
    # водные ванны с мостками
    b.fill(134, 44, 140, 48, F_WATER)
    b.fill(135, 45, 139, 47, F_WATER)
    b.deco(134, 46, BRIDGE)
    b.deco(135, 46, BRIDGE2)
    b.deco(136, 46, BRIDGE)
    b.fill(162, 60, 168, 66, F_WATER)
    b.deco(164, 63, BRIDGE)
    b.deco(165, 63, BRIDGE2)
    # кирки, факелы
    b.deco(140, 52, PICKAXE)
    b.deco(155, 60, PICKAXE)
    b.deco(145, 68, SHOVEL)
    for tx in (132, 144, 156, 168):
        b.torch_wall(tx, 40)
    # замёрзшие шахтёры/водолазы
    b.deco(142, 58, E_FARMER)
    b.deco(152, 44, E_DIVER)
    b.deco(158, 68, E_FARMER)
    # лут
    b.potion(166, 44, "speed")
    b.potion(132, 70, "rainbow")
    b.coin(168, 52, 20)
    b.coin(136, 66, 15)
    b.trigger(148, 56, 8, 8, once=True, lines=[
        b.player_say("(шахта. рельсы, вагонетки, затопленные ванны.)"),
        b.player_say("Когда-то тут что-то добывали. Теперь только эхо."),
    ])
    # выход из шахты на север — в СЕВЕРНОЕ ОТДЕЛЕНИЕ (длинный обход к гаражу)
    b.vcorr(36, 44, 130, width=2, floor=F_BRICK)
    b.deco(130, 42, ARROW)

    # =====================================================================
    # M. СЕВЕРНОЕ ОТДЕЛЕНИЕ — палаты-ряд, вынужденная змейка I → J
    # =====================================================================
    n_x0, n_y0, n_x1, n_y1 = 96, 0, 150, 38
    n_rows = [4, 11, 18, 25, 32]
    for ry in n_rows:
        b.hcorr(n_x0, 146, ry, width=2, floor=F_LINE)
    for i in range(len(n_rows) - 1):
        if i % 2 == 1:
            b.vcorr(n_rows[i], n_rows[i + 1], 145, width=2, floor=F_LINE)  # стык справа
        else:
            b.vcorr(n_rows[i], n_rows[i + 1], n_x0, width=2, floor=F_LINE)  # стык слева
    # палаты между рядами (нижняя клетка ряда остаётся стеной)
    for ry in n_rows:
        for i in range(6):
            cx = n_x0 + 2 + i * 8
            b.room(cx, ry + 2, cx + 6, ry + 5, F_BRICK)
            b.deco(cx + 1, ry + 3, BED)
            b.deco(cx + 2, ry + 3, BED_LONG1)
            b.deco(cx + 4, ry + 4, STOOL)
            b.deco(cx + 5, ry + 4, E_CITIZEN if i % 2 else E_HUMAN)
            b.torch_wall(cx + 1, ry + 2)
            b.door(cx + 3, ry + 2, D_CLOSED)
            if rng.random() < 0.55:
                b.potion(cx + 2, ry + 4, rng.choice(["heart", "potion", "speed", "poison", "teleport"]))
            if rng.random() < 0.5:
                b.coin(cx + 5, ry + 2, rng.choice([5, 10, 15]))
    b.deco(112, 14, E_CITIZEN)
    b.deco(134, 28, E_CITIZEN)
    b.deco(122, 6, E_HUMAN)
    # вход из шахты I: на север, затем на запад, затем в нижний ряд отделения
    b.vcorr(36, 44, 130, width=2, floor=F_BRICK)
    b.hcorr(96, 130, 36, width=2, floor=F_BRICK)
    b.vcorr(32, 36, 96, width=2, floor=F_BRICK)
    # выход из отделения на восток — в гараж J
    b.hcorr(145, 150, 4, width=2, floor=F_LINE)
    b.vcorr(4, 14, 150, width=2, floor=F_LINE)
    b.fill(149, 13, 152, 16, F_BRICK)        # дверной проём в гараж
    b.deco(150, 20, ARROW)
    b.deco(148, 6, ARROW)
    b.trigger(110, 8, 8, 8, once=True, lines=[
        b.player_say("(северное отделение. снова палаты, снова все замерли.)"),
        b.player_say("Я тут вообще ни разу не был. А подвал — мой. Странно."),
    ])

    # =====================================================================
    # J. ГАРАЖ — северо-восток
    # =====================================================================
    b.room(150, 14, 192, 38, F_DECOR)
    # машины/грузовик/танк
    b.deco(156, 20, CAR)
    b.deco(160, 20, CAR)
    b.deco(164, 24, TRUCK1)
    b.deco(165, 24, TRUCK2)
    b.deco(172, 30, TANK)
    b.deco(180, 20, CAR)
    b.deco(184, 34, CART)
    # бочки, сундуки
    for i in range(4):
        b.deco(154 + i * 4, 36, BARREL)
        b.deco(155 + i * 4, 36, CHEST)
    # «начальники» в кабинете
    b.room(180, 16, 190, 26, F_CARPET_S)
    b.deco(184, 18, TABLE)
    b.deco(182, 18, E_KING)
    b.deco(186, 18, E_QUEEN)
    b.deco(188, 22, CHESS)
    b.door(184, 26, D_DECOR)
    # замёрзшие водители
    b.deco(158, 30, E_CITIZEN)
    b.deco(176, 36, E_FARMER)
    # лут
    b.potion(188, 36, "teleport")
    b.potion(152, 36, "heart")
    b.coin(190, 36, 20)
    b.coin(154, 18, 15)
    b.trigger(168, 30, 10, 8, once=True, lines=[
        b.player_say("(гараж. машины, грузовик... и танк. Тут и эвакуироваться было нечем.)"),
        b.player_say("Все застыли у своих дверей. Странный конец."),
    ])
    # южный выход в K (магазин) — змейка, чтобы путь к финалу был долгим.
    # Горлышко (184,44)-(184,45) ведёт из гаража в ВЕРХ змейки; остальные
    # столбцы закрыты стеной y=45, поэтому обойти змейку нельзя.
    b.carve(184, 39, F_BRICK)           # горлышко из гаража
    b.serpentine_v(184, 40, 76, amp=3, runs=5, width=2, floor=F_BRICK)
    b.fill(192, 76, 196, 76, F_BRICK)   # горлышко выхода змейки в магазин K
    b.vcorr(76, 78, 192, width=2, floor=F_BRICK)
    b.deco(184, 60, ARROW)
    b.deco(196, 70, ARROW)

    # =====================================================================
    # K. МАГАЗИН + ВЫХОД — восток, середина (САМЫЙ КОНЕЦ)
    # =====================================================================
    b.room(168, 78, 192, 104, F_CARPET_R)
    # прилавок, товары
    b.deco(174, 84, TABLE_LONG1)
    b.deco(175, 84, TABLE_LONG2)
    b.deco(176, 84, TABLE_LONG1)
    b.deco(177, 84, TABLE_LONG2)
    b.deco(173, 86, CHEST)
    b.deco(178, 86, CHEST)
    b.deco(172, 90, VASE)
    b.deco(180, 90, VASE)
    b.deco(170, 82, SIGN)
    b.deco(190, 82, SIGN)
    # замёрзший «покупатель»
    b.deco(186, 96, E_CITIZEN)
    # Навальный — продавец
    b.navalniy.append({"x": 176, "y": 90, "asset": "1", "name": NAVALNIY})
    # диалог с Навальным → открывает магазин
    b.trigger(174, 88, 6, 6, once=True, after="shop", lines=[
        b.say(NAVALNIY, "Привет, брат. Давно ты здесь бродишь?",
              portrait="navalniy/1.png", mood="default"),
        b.player_say("(Алексей Навальный?! Он тут ПРОДАЁТ?..)"),
        b.player_say("Слушай, а как тут выйти? Я тут весь комплекс оббежал."),
        b.say(NAVALNIY, "Выход — вон там, на восток. Но сначала загляни в магазин, поможем.",
              portrait="navalniy/2.png", mood="default"),
        b.player_say("Ладно. Покажи товар."),
    ])
    # монеты/зелья в магазине
    b.coin(170, 100, 10)
    b.coin(190, 100, 10)
    b.potion(182, 100, "heart")
    # ВЫХОД из подвала — восточная стена магазина
    b.exit = {"x": 193, "y": 89, "w": 3, "h": 5}
    b.fill(192, 89, 195, 93, F_BRICK)
    b.door(193, 90, D_DECOR_OPEN)
    b.door(193, 91, D_DECOR_OPEN)
    b.deco(192, 88, ARROW)
    b.deco(192, 94, ARROW)
    # финальный диалог у выхода (срабатывает триггером, завершает день)
    b.trigger(190, 88, 2, 6, once=True, after="exit", lines=[
        b.player_say("(вот он, выход. свежий воздух... кажется.)"),
        b.player_say("Я прошёл весь подвал. Время выбираться."),
    ])

    return b


def to_map_dict(b: Builder) -> dict:
    layers = [
        {"name": "Пол", "visible": True, "locked": False, "above": False,
         "tiles": b.floor, "sprites": []},
        {"name": "Стены", "visible": True, "locked": False, "above": False,
         "tiles": b.wall, "sprites": []},
        {"name": "Декор", "visible": True, "locked": False, "above": False,
         "tiles": b.decor, "sprites": []},
    ]
    return {
        "format": "sergey-bossfight-map",
        "version": 3,
        "name": "Локация Дня 3",
        "tile_sheet": "kenney_1-bit-pack/Tilesheet/colored_packed.png",
        "tile_size": 16,
        "tile_gap": 0,
        "sheet_cols": 49,
        "sheet_rows": 22,
        "width": W,
        "height": H,
        "layers": layers,
        "collision": b.collision,
        "tile_names": {},
        "spawn": b.spawn,
        "spawn_hp": {"mode": "fixed", "value": 20},
        "start_music": {"file": "", "loop": True, "stop_on_other": False},
        "tile_solid": b.tile_solid,
        "navalniy": b.navalniy,
        "potions": b.potions,
        "triggers": b.triggers,
        "coins": b.coins,
        "exit": b.exit,
    }


def bfs_path_len(collision, spawn, goal) -> int | None:
    """Длина кратчайшего пути (в тайлах) от spawn до goal по проходимым клеткам."""
    sx, sy = spawn["x"], spawn["y"]
    gx, gy = goal
    q = deque([(sx, sy, 0)])
    seen = {(sx, sy)}
    while q:
        x, y, d = q.popleft()
        if (x, y) == (gx, gy):
            return d
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen \
                    and collision[ny][nx] == 0:
                seen.add((nx, ny))
                q.append((nx, ny, d + 1))
    return None


def main() -> None:
    b = build()
    m = to_map_dict(b)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    # статистика
    ex = b.exit
    gx = ex["x"] + ex["w"] // 2
    gy = ex["y"] + ex["h"] // 2
    plen = bfs_path_len(b.collision, b.spawn, (gx, gy))
    walkable = sum(row.count(0) for row in b.collision)
    print(f"Карта сохранена: {OUT}")
    print(f"  размер: {W}×{H} тайлов ({W*32}×{H*32} px)")
    print(f"  проходимых клеток: {walkable}")
    print(f"  зелий: {len(b.potions)}, монет: {len(b.coins)}, триггеров: {len(b.triggers)}")
    print(f"  замёрзших жителей (entity): "
          f"{sum(1 for v in b.tile_solid if v.isdigit())}")
    print(f"  путь спавн→выход: {plen} тайлов ≈ {(plen or 0)*32/270:.0f} с при 270 px/с")


if __name__ == "__main__":
    main()
