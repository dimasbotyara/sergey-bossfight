# -*- coding: utf-8 -*-
"""Круглая травяная арена Ø2560 (`ARENA_RADIUS = 1280`) с чистой травой, цветами, деревьями и ящиками.

Обзор камеры — Ø1280 (`CAMERA_VIEW_RADIUS = 640`), то есть арена ровно в ДВА раза больше
диаметра видимой области. Слой земли (2560×2560) запекается один раз и переиспользуется
между попытками через `app._shared_ground_cache`.
"""
from __future__ import annotations

import math
import random

import pygame

from game.core.config import ARENA_RADIUS, get_data_dir
from game.core.utils import ARENA_SAFE_RADIUS, clamp_to_arena

# Версия запечённой земли на диске: bump при любом изменении _bake_ground или плитки (иначе загрузится старая картинка):
# v3 (0.1.1): запекание земли усилено (контрастнее лужайки/пятна/пучки/цветочки),
# поэтому старый дисковый кэш намеренно инвалидируем — иначе у игроков навсегда
# останется плоская «статичная» трава старой запеканки v2.
# v4: сама плитка grass_patch перегенерирована богатой (была почти одноцветной:
# 89% пикселей одного RGB) — у части игроков даже v3-запеканка поверх неё читалась
# как статичная заливка, поэтому кэш снова инвалидируем.
# v5: композит круговой маски переписан с BLEND_RGBA_MIN на numpy — на SDL 2.32+
# старый blend обнулял траву внутри круга (видна была только заливка (64,108,52)),
# и плоские v3/v4 кэши сохранялись на диск. Кэш снова инвалидируем.
# v6: ободок и пунктир разомкнуты у южных ворот (road проходит насквозь).
# v7: плитка/полянки/цветочки как на участке дачи.
# v8: дисковый кэш больше не подсовывает старую «залуженную» траву без цветов.
GROUND_CACHE_VERSION = 8
GROUND_CACHE_NAME = f"ground_cache_v{GROUND_CACHE_VERSION}.png"


def bake_grass_base(assets, width: int, height: int, seed: int = 7777) -> pygame.Surface:
    """Тот же самый код запекания травы, что и у арены, но на прямоугольник W×H.

    Плитка `grass_base` + мягкие лужайки/пятна/травинки/пучки/крапинки/цветочные
    полянки — статистически один-в-один с ареной (тот же генератор, тот же порядок
    слоёв). Используется оговоркой: `ArenaWorld._bake_ground` печёт круг и уже
    применяет маску/ободок поверх этого результата; участок дачи печёт просто
    прямоугольник — получится одна и та же трава везде.
    """
    ratio = (width * height) / (2560.0 * 2560.0)
    ground = pygame.Surface((width, height)).convert()
    ground.fill((64, 108, 52))
    rr = random.Random(seed)

    # Слой травы внутри прямоугольника: бесшовная чистая плитка `grass_base` (64×64).
    grass_layer = pygame.Surface((width, height), pygame.SRCALPHA)
    tile = getattr(assets, "grass_base", None)
    if tile is None:
        tile = getattr(assets, "grass_chunks", [None])[0]
    if tile is not None:
        tw, th = tile.get_width(), tile.get_height()
        for ty in range(0, height, th):
            for tx in range(0, width, tw):
                grass_layer.blit(tile, (tx, ty))

    def _inside(x: float, y: float) -> bool:
        return 8 <= x < width - 8 and 8 <= y < height - 4

    # Очень мягкие светлые лужайки (почти незаметные, без жёстких контуров).
    light_layer = pygame.Surface((width, height), pygame.SRCALPHA)
    for _ in range(int(52 * ratio * 3.1) + 40):
        ang = rr.uniform(0, math.tau)
        rad = rr.uniform(0, max(width, height) * 0.55)
        lx, ly = int(width / 2 + math.cos(ang) * rad), int(height / 2 + math.sin(ang) * rad)
        rx, ry = rr.randint(110, 260), rr.randint(90, 200)
        pygame.draw.ellipse(light_layer, (186, 236, 128, 22), (lx - rx, ly - ry, rx * 2, ry * 2))
    grass_layer.blit(light_layer, (0, 0))

    # Неброские пучки травы разного оттенка и размера.
    blades = pygame.Surface((width, height), pygame.SRCALPHA)
    for _ in range(int(6800 * ratio)):
        x, y = rr.randrange(width), rr.randrange(height)
        color = rr.choice(((38, 92, 40, 105), (188, 232, 116, 120), (66, 128, 50, 125)))
        h = rr.randint(4, 12)
        pygame.draw.line(blades, color, (x, y), (x + rr.randint(-3, 3), y - h), 1)
    grass_layer.blit(blades, (0, 0))

    # Разнообразие тона травы: заметные мягкие лужайки/тени.
    # Радиусы ограничены: раньше одиночное пятно 260×190 px перекрывало пол-участка
    # и читалось как «огромный тёмный круг на траве».
    patches = pygame.Surface((width, height), pygame.SRCALPHA)
    for _ in range(int(110 * ratio)):
        ang = rr.uniform(0, math.tau)
        rad = rr.uniform(0, max(width, height) * 0.55)
        lx, ly = int(width / 2 + math.cos(ang) * rad), int(height / 2 + math.sin(ang) * rad)
        rx, ry = rr.randint(56, 132), rr.randint(42, 96)
        col = rr.choice(((46, 88, 38, 72), (162, 210, 112, 58), (80, 132, 60, 52), (56, 108, 46, 64)))
        pygame.draw.ellipse(patches, col, (lx - rx, ly - ry, rx * 2, ry * 2))
    # Редкие земляные прогалины.
    for _ in range(max(6, int(10 * ratio))):
        ang = rr.uniform(0, math.tau)
        rad = rr.uniform(0, max(width, height) * 0.55)
        lx, ly = int(width / 2 + math.cos(ang) * rad), int(height / 2 + math.sin(ang) * rad)
        rx, ry = rr.randint(36, 90), rr.randint(24, 60)
        pygame.draw.ellipse(patches, (150, 124, 78, 48), (lx - rx, ly - ry, rx * 2, ry * 2))
    grass_layer.blit(patches, (0, 0))

    # Пушистые пучки травы: вееры из 3–5 травинок повыше обычных мазков.
    tufts = pygame.Surface((width, height), pygame.SRCALPHA)
    for _ in range(int(950 * ratio * 3.1) + 550):
        tx_, ty_ = rr.randrange(width), rr.randrange(height)
        if not _inside(tx_, ty_):
            continue
        for _b in range(rr.randint(3, 5)):
            col = rr.choice(((50, 114, 44, 215), (154, 210, 98, 205), (70, 140, 58, 230)))
            h = rr.randint(10, 18)
            pygame.draw.line(tufts, col, (tx_ + rr.randint(-4, 4), ty_), (tx_ + rr.randint(-6, 6), ty_ - h), 2)
    grass_layer.blit(tufts, (0, 0))

    # Мелкие крапинки разного оттенка.
    dots = pygame.Surface((width, height), pygame.SRCALPHA)
    for _ in range(int(3400 * ratio)):
        dx_, dy_ = rr.randrange(width), rr.randrange(height)
        if not _inside(dx_, dy_):
            continue
        col = rr.choice(((38, 90, 38, 135), (180, 226, 120, 120), (86, 140, 62, 135), (222, 240, 152, 95)))
        pygame.draw.rect(dots, col, (dx_, dy_, rr.randint(2, 4), rr.randint(2, 3)))
    grass_layer.blit(dots, (0, 0))

    # Одиночные луговые цветочки по всей траве.
    singles = pygame.Surface((width, height), pygame.SRCALPHA)
    _flower_cols = ((252, 228, 112, 240), (252, 162, 202, 240), (192, 172, 252, 240), (255, 255, 255, 240))
    for _ in range(int(1100 * ratio * 3.1) + 600):
        sx_, sy_ = rr.randrange(width), rr.randrange(height)
        if not _inside(sx_, sy_):
            continue
        col = rr.choice(_flower_cols)
        pygame.draw.rect(singles, col, (sx_ - 2, sy_, 5, 2))
        pygame.draw.rect(singles, col, (sx_, sy_ - 2, 2, 5))
    grass_layer.blit(singles, (0, 0))

    # Цветочные полянки.
    fg = pygame.Surface((width, height), pygame.SRCALPHA)
    flower_surfs = [_make_flower_sprite(k) for k in range(4)]
    for _ in range(int(92 * ratio * 3.1) + 45):
        ca = rr.uniform(0, math.tau)
        cr = rr.uniform(120, max(width, height) * 0.55)
        cx, cy = width / 2 + math.cos(ca) * cr, height / 2 + math.sin(ca) * cr
        for _j in range(rr.randint(5, 9)):
            fx = cx + rr.gauss(0, 26)
            fy = cy + rr.gauss(0, 20)
            if _inside(fx, fy):
                fl = rr.choice(flower_surfs)
                fg.blit(fl, (int(fx - 6), int(fy - 6)))
    grass_layer.blit(fg, (0, 0))

    ground.blit(grass_layer, (0, 0))
    try:
        ground = ground.convert()
    except Exception:
        pass
    return ground


def _make_flower_sprite(kind: int) -> pygame.Surface:
    """Маленький чистый цветочек без чёрного контура и без квадратного фона (12×12 SRCALPHA)."""
    sf = pygame.Surface((12, 12), pygame.SRCALPHA)
    cols = ((255, 238, 130), (255, 168, 212), (250, 252, 255), (198, 178, 255))
    col = cols[kind % len(cols)]
    pygame.draw.line(sf, (78, 140, 62), (6, 7), (6, 11), 1)
    for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0)):
        pygame.draw.circle(sf, col, (6 + dx, 5 + dy), 2)
    pygame.draw.circle(sf, (255, 196, 70), (6, 5), 1)
    return sf


class Prop:
    def __init__(self, kind: str, x: float, y: float, surf: pygame.Surface,
                 hp: float = 30.0, solid: bool = True, radius: float = 20.0) -> None:
        self.kind = kind            # 'tree' | 'bush' | 'crate' | 'barrel' | 'rim' | ...
        self.no_draw = False        # невидимый коллайдер (камни ободка)
        self.x = float(x)
        self.y = float(y)
        self.surf = surf
        self.hp = float(hp)
        self.max_hp = float(hp)
        self.solid = solid
        self.radius = float(radius)
        self.alive = True
        self.hit_flash = 0.0
        self.shake_t = 0.0

    @property
    def pos(self) -> pygame.Vector2:
        return pygame.Vector2(self.x, self.y)


# Деревья южной кромки, которые ВЫРВАНЫ всегда — это проём к дому.
# В обычном бою он тоже есть: если игрок заходит в эту зону, бой заканчивается
# (сдача / побег домой) — см. game/game/battle.py: BattleScene._check_surrender_zone().
PATH_TREE_INDEXES = (14, 15, 16, 17)

# Зона «прохода» в южной кромке (мировые координаты): если игрок заходит сюда в бою,
# он уходит домой — бой считается проигранным без смерти.
SURRENDER_ZONE = pygame.Rect(-330, ARENA_RADIUS - 300, 660, 620)


class ArenaWorld:
    def __init__(self, assets, ground_cache: pygame.Surface | None = None, *, path_open: bool = True,
                 rim_colliders: bool = False) -> None:
        self.assets = assets
        self.rng = random.Random(20261220)
        self.path_open = bool(path_open)
        # Заметка: `rim_colliders=True` больше ничего не включает — невидимые
        # коллайдеры ободка удалены: они не давали проходить или проталкивали
        # игрока на границе арены (тот самый «клиппинг в кусты/камни»).
        self.props: list[Prop] = []
        self.crates_list: list[Prop] = []
        self.barrels_list: list[Prop] = []
        self._circle_cache: pygame.Surface | None = None
        self._ring_cache: pygame.Surface | None = None
        self._build_props()
        if ground_cache is not None:
            self.ground_cache = ground_cache
        else:
            # Сначала пробуем готовый PNG с диска (декод C-кодом ~0.05с против ~0.4с запекания):
            self.ground_cache = self._load_ground_from_disk()
            if self.ground_cache is None:
                self.ground_cache = self._bake_ground()
                self._save_ground_to_disk_async(self.ground_cache)

    # ------------------------------------------------------------------
    def _ground_cache_path(self):
        try:
            return get_data_dir() / GROUND_CACHE_NAME
        except Exception:
            return None

    def _load_ground_from_disk(self) -> pygame.Surface | None:
        p = self._ground_cache_path()
        if p is None or not p.exists():
            return None
        try:
            im = pygame.image.load(str(p))
            if im.get_size() == (ARENA_RADIUS * 2, ARENA_RADIUS * 2):
                try:
                    im = im.convert()
                except pygame.error:
                    pass
                return im
        except Exception:
            # Битый / старый не-PNG кэш (ранее `.png.tmp` сохранялся как TGA) — удаляем, чтобы перезаписать:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass
        return None

    def _save_ground_to_disk_async(self, surf: pygame.Surface) -> None:
        """Сохраняет запечённую землю в PNG ФОНОВЫМ потоком (копия поверхности в главном потоке,
        запись файла — в отдельном): старт/рестарт боя не ждёт диск, а следующий запуск игры
        подхватит готовый кэш. Ошибки молча игнорируем — запекание всегда работает как fallback."""
        p = self._ground_cache_path()
        if p is None:
            return
        try:
            snapshot = surf.copy()
        except Exception:
            return
        import threading

        def _write() -> None:
            try:
                # ВАЖНО: расширение временного файла должно быть `.png` (+ явный name_hint="PNG"),
                # иначе pygame.image.save() на `.png.tmp` пишет несжатый TGA, который потом не грузится!
                tmp = p.with_name(f"{p.stem}.tmp.png")
                pygame.image.save(snapshot, str(tmp), "PNG")
                tmp.replace(p)   # атомарно: битый/недописанный кэш при крэше не достанется загрузке
            except Exception:
                pass

        threading.Thread(target=_write, daemon=True, name="ground-cache-save").start()

    # ------------------------------------------------------------------
    def _is_free(self, x: float, y: float, min_d: float, ignore_bush: bool = True) -> bool:
        p = pygame.Vector2(x, y)
        if p.length() < 290:
            return False
        if (p - pygame.Vector2(0, 175)).length() < 200:
            return False
        for pr in self.props:
            if ignore_bush and pr.kind == "bush":
                continue
            if (pr.pos - p).length() < min_d:
                return False
        return True

    def _build_props(self) -> None:
        a = self.assets

        def _tree_surf() -> pygame.Surface:
            # Венок и рощи — смесь круглых деревьев и сосен (полноценные, с верхушками):
            pine = getattr(a, "tree_pine_surf", None)
            if pine is not None and self.rng.random() < 0.38:
                return pine
            return a.tree_surf

        # 1) Опоясывающий лесной венок у кромки круга (76 деревьев).
        #    В южной кромке вырвано 4 дерева (PATH_TREE_INDEXES) — проём к дому.
        #    ВАЖНО: RNG тратится ОДИНАКОВО для каждого индекса кольца, даже для вырванных
        #    деревьев — иначе смещается последовательность и вся остальная раскладка
        #    (внутренние деревья, кусты, ящики, бочки) меняется местами.
        for i in range(64):
            ang = math.tau * i / 64.0 + self.rng.uniform(-0.018, 0.018)
            rr = ARENA_RADIUS - 16.0 + self.rng.uniform(-28.0, 8.0)
            surf = _tree_surf()
            if self.path_open and i in PATH_TREE_INDEXES:
                continue
            px, py = math.cos(ang) * rr, math.sin(ang) * rr
            t = Prop("tree", px, py, surf, hp=9999, solid=False, radius=22.0)
            # Деревья на самом кольце 1235 мягко отталкивают (solid=True, но центр ствола за краем):
            t.solid = True
            self.props.append(t)

        # 2) Внутренние деревья для тактических укрытий (20 шт., ствол ~48px):
        for _ in range(14):
            for _try in range(60):
                ang = self.rng.uniform(0, math.tau)
                rr = self.rng.uniform(480.0, 1060.0)
                px, py = math.cos(ang) * rr, math.sin(ang) * rr
                if self._is_free(px, py, 185.0):
                    self.props.append(Prop("tree", px, py, _tree_surf(), hp=9999, solid=True, radius=22.0))
                    break

        # 3) Мягкие кусты (декор, сквозь них можно проходить) — три процедурных варианта вперемешку:
        bush_surfs = getattr(a, "bush_surfs", None) or [a.bush_surf]
        for _ in range(28):
            ang = self.rng.uniform(0, math.tau)
            rr = self.rng.uniform(300.0, ARENA_SAFE_RADIUS - 35)
            px, py = math.cos(ang) * rr, math.sin(ang) * rr
            self.props.append(Prop("bush", px, py, self.rng.choice(bush_surfs), hp=9999, solid=False, radius=14.0))

        # 4) Разбиваемые деревянные ящики (26 шт.):
        placed = 0
        for _try in range(900):
            if placed >= 22:
                break
            ang = self.rng.uniform(0, math.tau)
            rr = self.rng.uniform(330.0, ARENA_SAFE_RADIUS - 110.0)
            px, py = math.cos(ang) * rr, math.sin(ang) * rr
            if self._is_free(px, py, 98.0):
                pr = Prop("crate", px, py, a.crate_surf, hp=30.0, solid=True, radius=20.0)
                self.props.append(pr)
                self.crates_list.append(pr)
                placed += 1

        # 5) Взрывоопасные бочки (12 шт.):
        placed_b = 0
        for _try in range(900):
            if placed_b >= 10:
                break
            ang = self.rng.uniform(0, math.tau)
            rr = self.rng.uniform(350.0, ARENA_SAFE_RADIUS - 130.0)
            px, py = math.cos(ang) * rr, math.sin(ang) * rr
            if self._is_free(px, py, 120.0):
                pr = Prop("barrel", px, py, a.barrel_surf, hp=24.0, solid=True, radius=18.0)
                self.props.append(pr)
                self.barrels_list.append(pr)
                placed_b += 1

        # 6) «Зелёные круглые кусты» ободка арены — настоящий забор: твёрдые коллайдеры
        #    (сами круги запечены в землю — здесь только физика, без отрисовки).
        #    Южные ворота (к дому) остаются свободным проходом.
        for i in range(220):
            ang = math.tau * i / 220.0
            px, py = math.cos(ang) * (ARENA_RADIUS - 6.0), math.sin(ang) * (ARENA_RADIUS - 6.0)
            if self.path_open and py > 0.0 and abs(px) < 370.0 and py > 1000.0:
                continue
            rim = Prop("rim_bush", px, py, bush_surfs[0], hp=9999, solid=True, radius=13.0)
            rim.no_draw = True
            self.props.append(rim)


    # ------------------------------------------------------------------
    def draw_ring(self, surf: pygame.Surface, camera) -> None:
        """Только каменный ободок и пунктирная линия безопасного круга (прозрачная подложка).

        Для сюжетных сцен, где арена лежит ПОВЕРХ той же запечённой травы участка:
        полная 2560×2560-запеканка там не нужна и только раздваивала картинку земли."""
        cache = getattr(self, "_ring_cache", None)
        if cache is None:
            S = ARENA_RADIUS * 2
            C = ARENA_RADIUS
            cache = pygame.Surface((S, S), pygame.SRCALPHA)

            def _in_south_gap(px: float, py: float) -> bool:
                return py > C and abs(px - C) < 370.0 and (py - C) > 1000.0

            # Каменистый ободок (те же камни, что и в полной запеканке):
            for i in range(280):
                a0 = math.tau * i / 280.0
                cx = C + math.cos(a0) * (C - 5)
                cy = C + math.sin(a0) * (C - 5)
                if self.path_open and _in_south_gap(cx, cy):
                    continue
                pygame.draw.circle(cache, (110, 146, 86), (int(cx), int(cy)), 12)
                pygame.draw.circle(cache, (154, 192, 122), (int(cx - 2), int(cy - 2)), 7)
            # Пунктирная линия безопасного круга:
            for i in range(160):
                a0 = math.tau * i / 160.0
                a1 = a0 + (math.tau / 160.0) * 0.52
                x0, y0 = C + math.cos(a0) * ARENA_SAFE_RADIUS, C + math.sin(a0) * ARENA_SAFE_RADIUS
                x1, y1 = C + math.cos(a1) * ARENA_SAFE_RADIUS, C + math.sin(a1) * ARENA_SAFE_RADIUS
                if self.path_open and _in_south_gap(x0, y0):
                    continue
                pygame.draw.line(cache, (238, 248, 182), (int(x0), int(y0)), (int(x1), int(y1)), 4)
            self._ring_cache = cache
        # Блит только видимой части (та же схема координат, что и у draw_ground):
        sw, sh = surf.get_size()
        z = float(getattr(camera, "zoom", 1.0)) or 1.0
        wx0, wy0 = camera.screen_to_world_xy(0, 0)
        wx1, wy1 = camera.screen_to_world_xy(sw, sh)
        wxa, wxb = min(wx0, wx1), max(wx0, wx1)
        wya, wyb = min(wy0, wy1), max(wy0, wy1)
        S = ARENA_RADIUS * 2
        gx0 = int(math.floor(wxa + ARENA_RADIUS))
        gy0 = int(math.floor(wya + ARENA_RADIUS))
        gx1 = int(math.ceil(wxb + ARENA_RADIUS))
        gy1 = int(math.ceil(wyb + ARENA_RADIUS))
        src_r = pygame.Rect(gx0, gy0, max(1, gx1 - gx0), max(1, gy1 - gy0)).clip(pygame.Rect(0, 0, S, S))
        if src_r.w <= 0 or src_r.h <= 0:
            return
        piece = cache.subsurface(src_r)
        ex, ey = camera.world_to_screen_xy(src_r.left - ARENA_RADIUS, src_r.top - ARENA_RADIUS)
        dw, dh = max(1, int(math.ceil(src_r.w * z))), max(1, int(math.ceil(src_r.h * z)))
        if (dw, dh) != piece.get_size():
            piece = pygame.transform.scale(piece, (dw, dh))
        surf.blit(piece, (ex, ey))

    def _bake_ground(self) -> pygame.Surface:
        """Запекает круг Ø2560 травы (общая запеканка) + каменный ободок + пунктир.

        Трава внутри круга — ровно та же `bake_grass_base`, что и на участке дачи,
        поэтому «арена» и «участок» выглядят как одна земля. Снаружи круга — густая
        тёмная поляна. В южной кромке (ворота к дому, PATH_TREE_INDEXES) ободок
        и пунктир РАЗОМКНУТЫ — дорога проходит насквозь.
        """
        S = ARENA_RADIUS * 2
        C = ARENA_RADIUS
        # Базовая трава на весь квадрат (один и тот же код, что и на участке):
        ground = bake_grass_base(self.assets, S, S, seed=7777)

        # Внешняя тёмная поляна вокруг круга: отрезаем травой по кругу и рисуем снаружи.
        # Сначала — сами мазки на подложке (потом трава закроет середину):
        outer = pygame.Surface((S, S)).convert()
        outer.fill((64, 108, 52))
        rr = random.Random(7777)
        for _ in range(1800):
            ang = rr.uniform(0, math.tau)
            rad = rr.uniform(ARENA_RADIUS - 20, ARENA_RADIUS * 1.45)
            gx, gy = int(C + math.cos(ang) * rad), int(C + math.sin(ang) * rad)
            if 0 <= gx < S - 8 and 0 <= gy < S - 8:
                col = rr.choice(((56, 96, 46), (74, 122, 60), (88, 138, 68)))
                pygame.draw.circle(outer, col, (gx, gy), rr.randint(4, 11))

        # Круговая обрезка травы — numpy-композитом (см. примечание к GROUND_CACHE_VERSION=5):
        try:
            import numpy as _np
        except ImportError:
            _np = None

        if _np is not None:
            _xs = _np.arange(S)[:, None]
            _ys = _np.arange(S)[None, :]
            _inside = (_xs - C) ** 2 + (_ys - C) ** 2 <= C * C
            _grass_rgb = pygame.surfarray.array3d(ground)
            _outer_rgb = pygame.surfarray.array3d(outer)
            _outer_rgb[_inside] = _grass_rgb[_inside]
            ground = pygame.surfarray.make_surface(_outer_rgb)
            try:
                ground = ground.convert()
            except Exception:
                pass
            if ground.get_at((C, C))[:3] == (64, 108, 52):
                ground = bake_grass_base(self.assets, S, S, seed=7777).convert()
        else:
            mask_src = pygame.Surface((S, S), pygame.SRCALPHA)
            pygame.draw.circle(mask_src, (255, 255, 255, 255), (C, C), C)
            mask = pygame.mask.from_surface(mask_src)
            grass_circle = mask.to_surface(setsurface=ground, unsetcolor=(0, 0, 0, 0))
            if grass_circle is not None:
                outer.blit(grass_circle, (0, 0))
                ground = outer
            else:
                ground = bake_grass_base(self.assets, S, S, seed=7777).convert()

        # Проём в южной кромке (ворота к дому): ободок и пунктир там не рисуем.
        # px/py — пиксельные координаты запечённой картинки (центр круга в C,C).
        def _in_south_gap(px: float, py: float) -> bool:
            return py > C and abs(px - C) < 370.0 and (py - C) > 1000.0

        # Каменистый ободок по периметру арены Ø2560 (разомкнут у ворот):
        for i in range(280):
            a0 = math.tau * i / 280.0
            cx = C + math.cos(a0) * (C - 5)
            cy = C + math.sin(a0) * (C - 5)
            if self.path_open and _in_south_gap(cx, cy):
                continue
            pygame.draw.circle(ground, (110, 146, 86), (int(cx), int(cy)), 12)
            pygame.draw.circle(ground, (154, 192, 122), (int(cx - 2), int(cy - 2)), 7)

        # Пунктирная светлая линия безопасного круга (тоже разомкнута у ворот):
        for i in range(160):
            a0 = math.tau * i / 160.0
            a1 = a0 + (math.tau / 160.0) * 0.52
            x0, y0 = C + math.cos(a0) * ARENA_SAFE_RADIUS, C + math.sin(a0) * ARENA_SAFE_RADIUS
            x1, y1 = C + math.cos(a1) * ARENA_SAFE_RADIUS, C + math.sin(a1) * ARENA_SAFE_RADIUS
            if self.path_open and _in_south_gap(x0, y0):
                continue
            pygame.draw.line(ground, (238, 248, 182), (int(x0), int(y0)), (int(x1), int(y1)), 4)

        return ground

    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        for pr in self.props:
            if pr.hit_flash > 0:
                pr.hit_flash = max(0.0, pr.hit_flash - dt)
            if pr.shake_t > 0:
                pr.shake_t = max(0.0, pr.shake_t - dt)

    def push_out(self, pos: pygame.Vector2, radius: float, only_solid: bool = True,
                 *, clamp_circle: bool = True) -> pygame.Vector2:
        """Выталкивает из твёрдых пропсов. ``clamp_circle=False`` — не ограничивать круг
        арены (нужно для выхода через южный проём к дому, например при сдаче в бою)."""
        out = pygame.Vector2(pos)
        for pr in self.props:
            if not pr.alive or (only_solid and not pr.solid):
                continue
            dx = out.x - pr.x
            dy = out.y - pr.y
            rr = radius + pr.radius
            d2 = dx * dx + dy * dy
            if 1e-6 < d2 < rr * rr:
                d = math.sqrt(d2)
                push = (rr - d) / d
                out.x += dx * push
                out.y += dy * push
            elif d2 <= 1e-6:
                out.x += rr
        if clamp_circle:
            return clamp_to_arena(out, margin=radius)
        return out

    def _circle_clipped(self) -> pygame.Surface:
        """Копия земли, обрезанная строго по кругу арены (камень rim и пунктир внутри).

        Нужна сюжетке: там под ареной лежит такая же трава участка, поэтому «внешний»
        плоский прямоугольник запечёнки показывать нельзя — только сам круг с ободком.
        """
        if self._circle_cache is not None:
            return self._circle_cache
        src = self.ground_cache
        S = src.get_width()
        cc = pygame.Surface((S, S), pygame.SRCALPHA)
        cc.blit(src, (0, 0))
        mask = pygame.Surface((S, S), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (S // 2, S // 2), S // 2)
        cc.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self._circle_cache = cc
        return cc

    # ------------------------------------------------------------------
    def draw_ground(self, surf: pygame.Surface, camera, *, clear: bool = True) -> None:
        """Рисует точную видимую область `ground_cache` в тех же экранных координатах, что и мир.

        ``clear=False`` — не заливать экран фоновым цветом за пределами кэша
        (сюжетка сначала рисует траву участка, поэтому арена только «докладывает»
        свой круг; сама по себе «тёмная поляна» этого кэша в сюжетке НЕ рисуется —
        снаружи круга остаётся трава участка, та же, что в бою, везде)."""
        sw, sh = surf.get_size()
        # Переводим экранный прямоугольник видимой области в мировые координаты:
        wx0, wy0 = camera.screen_to_world_xy(0, 0)
        wx1, wy1 = camera.screen_to_world_xy(sw, sh)
        wxa, wxb = min(wx0, wx1), max(wx0, wx1)
        wya, wyb = min(wy0, wy1), max(wy0, wy1)
        src_surf = self.ground_cache if clear else self._circle_clipped()  # вне круга — прозрачно (трава участка под аренной видна)
        S = src_surf.get_width()
        # В кэше мировая точка (wx, wy) лежит в пикселе (wx + ARENA_RADIUS, wy + ARENA_RADIUS):
        gx0 = int(math.floor(wxa + ARENA_RADIUS))
        gy0 = int(math.floor(wya + ARENA_RADIUS))
        gx1 = int(math.ceil(wxb + ARENA_RADIUS))
        gy1 = int(math.ceil(wyb + ARENA_RADIUS))
        src_r = pygame.Rect(gx0, gy0, max(1, gx1 - gx0), max(1, gy1 - gy0)).clip(pygame.Rect(0, 0, S, S))
        if src_r.w <= 0 or src_r.h <= 0:
            if clear:
                surf.fill((64, 108, 52))
            return
        piece = src_surf.subsurface(src_r)
        z = camera.zoom
        # Экранные координаты верхнего левого угла выбранного куска (мировая точка = src_r.left - ARENA_RADIUS):
        ex, ey = camera.world_to_screen_xy(src_r.left - ARENA_RADIUS, src_r.top - ARENA_RADIUS)
        dw, dh = max(1, int(math.ceil(src_r.w * z))), max(1, int(math.ceil(src_r.h * z)))
        # Заливаем фон только если кусок земли не перекрывает весь экран
        # (и только если вызывающий этого не отключил):
        if clear and (ex > 0 or ey > 0 or ex + dw < sw or ey + dh < sh):
            surf.fill((64, 108, 52))
        if (dw, dh) != piece.get_size():
            piece = pygame.transform.scale(piece, (dw, dh))
        surf.blit(piece, (ex, ey))


def build_plot_decor(rect: pygame.Rect, assets, *, seed: int = 20261225,
                     avoid: tuple[pygame.Rect, ...] = ()) -> list[Prop]:
    """Детерминированный декор участка ВНЕ круга арены: кусты и несколько деревьев
    в углах и вдоль заборов (замечание: внутри круга всё уже украшает ArenaWorld).

    Только визуал (solid=False), без коллизий — «красиво за пределами арены».
    """
    rng = random.Random(seed)
    decor: list[Prop] = []
    bush_surfs = getattr(assets, "bush_surfs", None) or [getattr(assets, "bush_surf", None)]
    bush_surfs = [b for b in bush_surfs if b is not None]
    tree_surfs = []
    ts = getattr(assets, "tree_surf", None)
    if ts is not None:
        tree_surfs.append(ts)
    pine = getattr(assets, "tree_pine_surf", None)
    if pine is not None:
        tree_surfs.append(pine)
    if not bush_surfs and not tree_surfs:
        return decor
    inset = rect.inflate(-80, -80)

    def _ok(x: float, y: float) -> bool:
        if math.hypot(x, y) < ARENA_RADIUS + 45.0:   # не лезем под круг арены
            return False
        p = pygame.Rect(int(x - 30), int(y - 30), 60, 60)
        for avoid_rect in avoid:
            if avoid_rect.colliderect(p):
                return False
        return True

    def _sample() -> tuple[float, float] | None:
        for _ in range(220):
            x = rng.uniform(inset.left, inset.right)
            y = rng.uniform(inset.top, inset.bottom)
            if _ok(x, y):
                return x, y
        return None

    # Деревья (редко, заметные) затем кусты (часто, фоновые):
    for _ in range(16):
        if not tree_surfs:
            break
        pt = _sample()
        if pt is None:
            break
        x, y = pt
        decor.append(Prop("decor_tree", x, y, rng.choice(tree_surfs), hp=9999, solid=False, radius=22.0))
    for _ in range(80):
        if not bush_surfs:
            break
        pt = _sample()
        if pt is None:
            break
        x, y = pt
        decor.append(Prop("decor_bush", x, y, rng.choice(bush_surfs), hp=9999, solid=False, radius=14.0))
    return decor


PLOT_GROUND_CACHE_VERSION = 9


def _plot_ground_cache_path():
    try:
        return get_data_dir() / f"plot_ground_v{PLOT_GROUND_CACHE_VERSION}.png"
    except Exception:
        return None


def _load_png_cache(p, size: tuple[int, int]) -> pygame.Surface | None:
    """PNG-кэш с диска (общая схема для запечёнок арены/участка/леса)."""
    if p is None or not p.exists():
        return None
    try:
        im = pygame.image.load(str(p))
        if im.get_size() != size:
            return None
        try:
            im = im.convert()
        except pygame.error:
            pass
        return im
    except Exception:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass
        return None


def _save_png_cache(p, surf: pygame.Surface) -> None:
    if p is None:
        return
    try:
        tmp = p.with_name(f"{p.stem}.tmp.png")
        pygame.image.save(surf, str(tmp), "PNG")
        tmp.replace(p)
    except Exception:
        pass


def _load_plot_ground(rect: pygame.Rect) -> pygame.Surface | None:
    """Готовую запеканку участка с диска (та же схема, что у кэша арены)."""
    p = _plot_ground_cache_path()
    if p is None or not p.exists():
        return None
    return _load_png_cache(p, (rect.w, rect.h))


def _save_plot_ground(surf: pygame.Surface) -> None:
    _save_png_cache(_plot_ground_cache_path(), surf)


def draw_grass_everywhere(surf: pygame.Surface, camera, tile, tile_cache: dict) -> None:
    """Бесшовная трава по всему экрану (мировое выравнивание) — «та же земля» везде,
    в том числе за пределами запечённой земли (лазейка вне круга арены / за участком).

    `tile` — запечённая 64×64-плитка `grass_base`; `tile_cache` — {"scaled": {zoom_px: Surface}}.
    """
    if tile is None:
        return
    sw, sh = surf.get_size()
    z = float(getattr(camera, "zoom", 1.0)) or 1.0
    tw, th = tile.get_width(), tile.get_height()
    use = tile
    ts = max(8, int(round(tw * z)))
    if ts != tw:
        scaled = tile_cache.get("scaled", {}).get(ts)
        if scaled is None:
            scaled = pygame.transform.scale(tile, (ts, max(1, int(round(th * z)))))
            tile_cache.setdefault("scaled", {})[ts] = scaled
        use = scaled
    wx0, wy0 = camera.screen_to_world_xy(0, 0)
    wx1, wy1 = camera.screen_to_world_xy(sw, sh)
    wxa, wxb = min(wx0, wx1), max(wx0, wx1)
    wya, wyb = min(wy0, wy1), max(wy0, wy1)
    wy = math.floor(wya / th) * th
    while wy < wyb:
        wx = math.floor(wxa / tw) * tw
        while wx < wxb:
            ex, ey = camera.world_to_screen_xy(wx, wy)
            surf.blit(use, (ex, ey))
            wx += tw
        wy += th


class PlotGround:
    """Трава всего участка дачи — ровно та же запеканка, что и у арены.

    Использует общий `bake_grass_base` (ту же плитку, те же мягкие пятна,
    травинки, пучки, крапинки и цветочные полянки), поэтому «арена» и «участок»
    выглядят как одна земля. И за забором — ровно та же трава: бесшовная плитка
    `grass_base`, выровненная по миру, под запечённым прямоугольником участка.
    """

    def __init__(self, assets, rect: pygame.Rect) -> None:
        self.rect = pygame.Rect(rect)
        self._tile = getattr(assets, "grass_base", None)
        if self._tile is None:
            chunks = getattr(assets, "grass_chunks", [None])
            self._tile = chunks[0] if chunks else None
        self._tile_scaled: dict[int, pygame.Surface] = {}
        cached = _load_plot_ground(self.rect)
        if cached is not None:
            self.surf = cached
        else:
            self.surf = bake_grass_base(assets, self.rect.w, self.rect.h, seed=7777)
            _save_plot_ground(self.surf)

    def _draw_tiled_grass(self, surf: pygame.Surface, camera, z: float) -> None:
        """Бесшовная плитка травы по всему экрану — общая реализация `draw_grass_everywhere`."""
        draw_grass_everywhere(surf, camera, self._tile, {"scaled": self._tile_scaled})

    def draw(self, surf: pygame.Surface, camera) -> None:
        """Заливает экран той же травой (плитка вне участка), затем кладёт видимую часть запечённой травы."""
        sw, sh = surf.get_size()
        surf.fill((64, 108, 52))
        z = float(getattr(camera, "zoom", 1.0)) or 1.0
        self._draw_tiled_grass(surf, camera, z)
        wx0, wy0 = camera.screen_to_world_xy(0, 0)
        wx1, wy1 = camera.screen_to_world_xy(sw, sh)
        wxa, wxb = min(wx0, wx1), max(wx0, wx1)
        wya, wyb = min(wy0, wy1), max(wy0, wy1)
        gx0 = max(0, int(math.floor(wxa - self.rect.left)))
        gy0 = max(0, int(math.floor(wya - self.rect.top)))
        gx1 = min(self.surf.get_width(), int(math.ceil(wxb - self.rect.left)))
        gy1 = min(self.surf.get_height(), int(math.ceil(wyb - self.rect.top)))
        if gx1 <= gx0 or gy1 <= gy0:
            return
        piece = self.surf.subsurface(pygame.Rect(gx0, gy0, gx1 - gx0, gy1 - gy0))
        ex, ey = camera.world_to_screen_xy(gx0 + self.rect.left, gy0 + self.rect.top)
        dw, dh = max(1, int(math.ceil(piece.get_width() * z))), max(1, int(math.ceil(piece.get_height() * z)))
        if (dw, dh) != piece.get_size():
            piece = pygame.transform.scale(piece, (dw, dh))
        surf.blit(piece, (ex, ey))
